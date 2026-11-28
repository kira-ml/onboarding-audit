"""Typed HTTP client used by the Streamlit frontend."""

from __future__ import annotations

from typing import Any

import requests

from .config import api_token


class ApiError(RuntimeError):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class ApiClient:
    def __init__(self, base_url: str, timeout: float = 60.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.headers = {}
        token = api_token()
        if token:
            self.headers["Authorization"] = f"Bearer {token}"

    def _request(self, method: str, path: str, **kwargs) -> Any:
        url = f"{self.base_url}{path}"
        headers = {**self.headers, **kwargs.pop("headers", {})}
        timeout = kwargs.pop("timeout", self.timeout)
        try:
            response = requests.request(
                method, url, timeout=timeout, headers=headers, **kwargs
            )
        except requests.RequestException as exc:
            raise ApiError(
                f"API unreachable at {self.base_url}. Start the backend with "
                "`uvicorn onboarding_audit.app.api:app --port 8000`."
            ) from exc
        if response.status_code >= 400:
            detail = response.text
            try:
                payload = response.json()
                detail = payload.get("detail", payload)
            except ValueError:
                pass
            raise ApiError(f"{response.status_code}: {detail}", response.status_code)
        if "application/json" in response.headers.get("content-type", ""):
            try:
                return response.json()
            except ValueError as exc:
                raise ApiError(
                    "invalid JSON response from API", response.status_code
                ) from exc
        return response.text

    def health(self) -> dict:
        return self._request("GET", "/health", timeout=5)

    def stats(self) -> dict:
        return self._request("GET", "/api/stats")

    def configs(self) -> list[str]:
        return self._request("GET", "/api/configs")["configs"]

    def list_runs(self, limit: int = 50) -> list[dict]:
        return self._request("GET", "/api/runs", params={"limit": limit})

    def get_run(self, run_id: str) -> dict:
        return self._request("GET", f"/api/runs/{run_id}")

    def get_events(self, run_id: str) -> list[dict]:
        return self._request("GET", f"/api/runs/{run_id}/events")

    def get_memo(self, run_id: str) -> str:
        return self._request("GET", f"/api/runs/{run_id}/memo")

    def create_demo(self) -> dict:
        return self._request("POST", "/api/demo", timeout=120)

    def create_run(
        self,
        *,
        log,
        candidate,
        config_name: str,
        capacity: float,
        observation_assumption: str,
        propensity_model: str,
        reliability_boot: int,
    ) -> dict:
        log.seek(0)
        candidate.seek(0)
        files = {
            "log": (log.name, log, "application/octet-stream"),
            "candidate": (candidate.name, candidate, "application/octet-stream"),
        }
        data = {
            "config_name": config_name,
            "capacity": str(capacity),
            "observation_assumption": observation_assumption,
            "propensity_model": propensity_model,
            "reliability_boot": str(reliability_boot),
        }
        return self._request("POST", "/api/runs", files=files, data=data, timeout=300)
