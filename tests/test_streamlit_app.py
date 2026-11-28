"""Headless Streamlit smoke tests against a running API."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
import requests

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
API = os.getenv("API_URL", "http://localhost:8000").rstrip("/")

pytestmark = pytest.mark.integration


def _api_up() -> bool:
    try:
        return requests.get(f"{API}/health", timeout=3).status_code == 200
    except requests.RequestException:
        return False


@pytest.mark.skipif(not _api_up(), reason="API is not running")
def test_streamlit_pages_render_without_exception() -> None:
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.sidebar.radio[0].options == [
        "Overview",
        "New evaluation",
        "Run history",
        "Run detail",
        "System",
    ]

    for page in ["New evaluation", "Run history", "Run detail", "System"]:
        at.sidebar.radio[0].set_value(page)
        at.run()
        assert not at.exception, (page, [e.value for e in at.exception])


@pytest.mark.skipif(not _api_up(), reason="API is not running")
def test_streamlit_renders_completed_run() -> None:
    runs = requests.get(f"{API}/api/runs", timeout=5).json()
    completed = [r for r in runs if r.get("status") == "completed"]
    if not completed:
        pytest.skip("no completed run is available")
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60).run()
    at.session_state["run_id"] = completed[0]["id"]
    at.session_state["page"] = "Run detail"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.tabs
    assert any("Memo" == tab.label for tab in at.tabs)
