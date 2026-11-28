import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location(
        "summarize_audit", ROOT / "scripts" / "summarize_reliability_audit.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_binomial_bounds_zero_failures():
    module = _load()
    lower, upper = module._binomial_bounds(0, 2)
    assert lower == 0.0
    assert upper == pytest.approx(0.7764, abs=5e-4)


def test_binomial_bounds_all_failures():
    module = _load()
    lower, upper = module._binomial_bounds(13, 13)
    assert lower == pytest.approx(0.7942, abs=5e-4)
    assert upper == 1.0

    lower5, upper5 = module._binomial_bounds(5, 5)
    assert lower5 == pytest.approx(0.5493, abs=5e-4)
    assert upper5 == 1.0
