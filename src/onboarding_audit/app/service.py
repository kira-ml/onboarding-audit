"""Evaluation orchestration: run the existing report pipeline and persist results."""

from __future__ import annotations

import json
import logging
import math
import uuid
from pathlib import Path

from ..report import run_report
from .config import ARTIFACT_ROOT
from .repository import RunRepository

logger = logging.getLogger(__name__)


def _json_safe(value):
    """Replace non-finite floats and non-JSON scalars before persistence."""
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if value is None or isinstance(value, (str, int, bool)):
        return value
    if hasattr(value, "item"):
        return _json_safe(value.item())
    return str(value)


class EvaluationService:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    def run(
        self,
        run_id: uuid.UUID,
        *,
        log_path: Path,
        candidate_path: Path,
        config_path: Path,
        capacity: float,
        observation_assumption: str,
        propensity_model: str,
        reliability_boot: int,
    ) -> None:
        with self.session_factory() as session:
            RunRepository(session).mark_running(run_id, "Evaluation started")

        out_dir = ARTIFACT_ROOT / "runs" / str(run_id)
        out_dir.mkdir(parents=True, exist_ok=True)
        try:
            result = run_report(
                log_path,
                candidate_path,
                config_path,
                out_dir,
                capacity=capacity,
                observation_assumption=observation_assumption,
                propensity_model=propensity_model,
                reliability_n_boot=reliability_boot,
            )
            payload = json.loads(Path(result.report_path).read_text(encoding="utf-8"))
            payload = _json_safe(payload)
            result_json = payload.get("result", payload)
            diagnostics = result_json.get("diagnostics", {})
            reliability = diagnostics.get("reliability", {})
            profile = reliability.get("profile", {})
            grade = str(profile.get("grade", "not available"))
            comparison = result_json.get("comparison", {}) or {}
            decision = str(
                comparison.get("decision")
                or result.comparison.get("decision")
                or "not identified"
            )
            memo = Path(result.memo_path).read_text(encoding="utf-8")
            with self.session_factory() as session:
                RunRepository(session).complete(
                    run_id,
                    n_rows=int(result.n),
                    p0_n=int(result.p0_n),
                    observed_n=int(result.observed_n),
                    grade=grade,
                    decision=decision,
                    estimates=result_json.get("estimates", {}),
                    reliability=reliability,
                    comparison=comparison,
                    result_json=payload,
                    memo_md=memo,
                )
            logger.info("run %s completed with grade %s", run_id, grade)
        except Exception as exc:
            logger.exception("run %s failed", run_id)
            try:
                with self.session_factory() as session:
                    RunRepository(session).fail(run_id, str(exc))
            except Exception:
                logger.exception("could not record failure for run %s", run_id)
            raise
