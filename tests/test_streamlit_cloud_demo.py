"""Cloud demo entrypoint smoke test; no API or PostgreSQL required."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def test_cloud_demo_runs_in_process(monkeypatch) -> None:
    monkeypatch.setenv("ONBOARDING_DEMO", "1")
    at = AppTest.from_file(
        str(ROOT / "app" / "streamlit_app.py"), default_timeout=90
    ).run()
    assert not at.exception, [e.value for e in at.exception]

    run_demo = next(button for button in at.button if button.label == "Run demo")
    run_demo.click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.tabs
    assert any(tab.label == "Memo" for tab in at.tabs)
