"""Streamlit Community Cloud entrypoint.

This entrypoint runs the report pipeline in-process and keeps demo runs in the
browser session. It does not need the local FastAPI server or PostgreSQL.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

os.environ["ONBOARDING_DEMO"] = "1"

from onboarding_audit.app.ui import main

main()
