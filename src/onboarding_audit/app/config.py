"""Application configuration for the PostgreSQL + Streamlit MVP."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CONFIG_DIR = ROOT / "configs"
ARTIFACT_ROOT = Path(os.getenv("ARTIFACT_ROOT", ROOT / "artifacts"))
ENV_FILE = ROOT / ".env"


def load_env(path: Path = ENV_FILE) -> None:
    """Load a minimal KEY=VALUE .env without overriding the process environment."""
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


load_env()


def _flag(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def database_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip()
    if not url:
        raise RuntimeError(
            "DATABASE_URL is not set. Copy .env.example to .env and provide a "
            "PostgreSQL URL."
        )
    return url


def test_database_url() -> str | None:
    value = os.getenv("TEST_DATABASE_URL", "").strip()
    return value or None


def api_url() -> str:
    return os.getenv("API_URL", "http://localhost:8000").rstrip("/")


def api_token() -> str:
    """Optional bearer token; empty means local-only, unauthenticated mode."""
    return os.getenv("API_TOKEN", "").strip()


def demo_mode() -> bool:
    """Run the Streamlit app in-process for Streamlit Community Cloud."""
    return _flag("ONBOARDING_DEMO", False)


def auto_create_schema() -> bool:
    """Explicit dev escape hatch; normal startup verifies Alembic head."""
    return _flag("AUTO_CREATE_SCHEMA", False)


def max_upload_mb() -> int:
    try:
        return max(1, int(os.getenv("MAX_UPLOAD_MB", "200")))
    except ValueError:
        return 200


def max_rows() -> int:
    try:
        return max(1_000, int(os.getenv("MAX_ROWS", "2000000")))
    except ValueError:
        return 2_000_000


def allowed_configs() -> list[str]:
    """Return config names that the API is allowed to load."""
    return sorted(p.name for p in CONFIG_DIR.glob("*.yaml") if p.is_file())


def config_path(name: str) -> Path:
    if name not in allowed_configs():
        raise ValueError(f"config {name!r} is not allowed")
    return CONFIG_DIR / name


def ensure_dirs() -> None:
    ARTIFACT_ROOT.mkdir(parents=True, exist_ok=True)
