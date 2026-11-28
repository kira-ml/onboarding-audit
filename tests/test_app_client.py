"""Contract test for the Streamlit HTTP client's multipart request."""

from __future__ import annotations

import io

from onboarding_audit.app import client as client_module
from onboarding_audit.app.client import ApiClient


class _Upload(io.BytesIO):
    def __init__(self, name: str, data: bytes):
        super().__init__(data)
        self.name = name


class _Response:
    status_code = 200
    text = '{"ok": true}'

    def __init__(self):
        self.headers = {"content-type": "application/json"}

    def json(self):
        return {"ok": True}


def test_create_run_sends_expected_multipart(monkeypatch) -> None:
    captured: dict = {}

    def fake_request(method, url, timeout, headers, **kwargs):
        captured.update(
            {
                "method": method,
                "url": url,
                "timeout": timeout,
                "headers": headers,
                **kwargs,
            }
        )
        return _Response()

    monkeypatch.setattr(client_module.requests, "request", fake_request)
    monkeypatch.setattr(client_module, "api_token", lambda: "")

    result = ApiClient("http://example.test").create_run(
        log=_Upload("log.csv", b"application_id,amount\nA1,10\n"),
        candidate=_Upload("candidate.csv", b"application_id,score\nA1,0.2\n"),
        config_name="case_study.yaml",
        capacity=0.05,
        observation_assumption="action",
        propensity_model="action",
        reliability_boot=100,
    )

    assert result == {"ok": True}
    assert captured["method"] == "POST"
    assert captured["url"] == "http://example.test/api/runs"
    assert captured["headers"] == {}
    assert captured["files"]["log"][0] == "log.csv"
    assert captured["files"]["candidate"][0] == "candidate.csv"
    assert captured["data"]["config_name"] == "case_study.yaml"
    assert captured["data"]["capacity"] == "0.05"
    assert captured["data"]["reliability_boot"] == "100"
