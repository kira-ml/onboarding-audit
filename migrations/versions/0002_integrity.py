"""Add database integrity constraints.

Revision ID: 0002_integrity
Revises: 0001_initial
Create Date: 2026-11-29

"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0002_integrity"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_check_constraint(
        "ck_evaluation_runs_status",
        "evaluation_runs",
        "status in ('queued', 'running', 'completed', 'failed')",
    )
    op.create_check_constraint(
        "ck_evaluation_runs_capacity",
        "evaluation_runs",
        "capacity > 0 and capacity <= 1",
    )
    op.create_check_constraint(
        "ck_evaluation_runs_observation",
        "evaluation_runs",
        "observation_assumption in ('action', 'outcome', 'unknown')",
    )
    op.create_check_constraint(
        "ck_evaluation_runs_propensity",
        "evaluation_runs",
        "propensity_model in ('action', 'covariate')",
    )
    op.create_check_constraint(
        "ck_evaluation_runs_boot",
        "evaluation_runs",
        "reliability_boot between 1 and 2000",
    )
    op.create_check_constraint(
        "ck_evaluation_runs_duration",
        "evaluation_runs",
        "duration_ms is null or duration_ms >= 0",
    )
    op.create_check_constraint(
        "ck_evaluation_runs_log_hash",
        "evaluation_runs",
        "log_sha256 is null or length(log_sha256) = 64",
    )
    op.create_check_constraint(
        "ck_evaluation_runs_candidate_hash",
        "evaluation_runs",
        "candidate_sha256 is null or length(candidate_sha256) = 64",
    )
    op.create_check_constraint(
        "ck_run_events_level",
        "run_events",
        "level in ('info', 'warning', 'error')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_run_events_level", "run_events", type_="check")
    op.drop_constraint(
        "ck_evaluation_runs_candidate_hash", "evaluation_runs", type_="check"
    )
    op.drop_constraint("ck_evaluation_runs_log_hash", "evaluation_runs", type_="check")
    op.drop_constraint("ck_evaluation_runs_duration", "evaluation_runs", type_="check")
    op.drop_constraint("ck_evaluation_runs_boot", "evaluation_runs", type_="check")
    op.drop_constraint(
        "ck_evaluation_runs_propensity", "evaluation_runs", type_="check"
    )
    op.drop_constraint(
        "ck_evaluation_runs_observation", "evaluation_runs", type_="check"
    )
    op.drop_constraint("ck_evaluation_runs_capacity", "evaluation_runs", type_="check")
    op.drop_constraint("ck_evaluation_runs_status", "evaluation_runs", type_="check")
