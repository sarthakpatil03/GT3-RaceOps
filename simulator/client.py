"""HTTP client for integrating the GT3 simulator with the Flask backend."""

import http.client
import json
import urllib.parse
from typing import Any, Dict, Optional, Tuple


class BackendApiError(RuntimeError):
    """Raised when the Flask backend returns an error or cannot be reached."""

    def __init__(self, message: str, status_code: Optional[int] = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class RaceOpsApiClient:
    """Standard-library HTTP JSON client for GT3 RaceOps backend endpoints."""

    def __init__(self, base_url: str = "http://127.0.0.1:5000", timeout: float = 5.0) -> None:
        cleaned = base_url.rstrip("/")
        parsed = urllib.parse.urlparse(cleaned)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError("base_url must use http:// or https:// with a valid host.")
        self.base_url = cleaned
        self._scheme = parsed.scheme
        self._host = parsed.hostname or "127.0.0.1"
        self._port = parsed.port or (443 if parsed.scheme == "https" else 80)
        self._base_path = parsed.path.rstrip("/")
        self.timeout = timeout

    def _request(
        self,
        method: str,
        path: str,
        payload: Optional[Dict[str, Any]] = None,
    ) -> Tuple[int, Dict[str, Any]]:
        """Execute an HTTP/HTTPS JSON request and raise BackendApiError on failure."""
        target_path = f"{self._base_path}{path}"
        headers = {"Accept": "application/json"}
        body: Optional[bytes] = None

        if payload is not None:
            body = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        conn_cls = (
            http.client.HTTPSConnection
            if self._scheme == "https"
            else http.client.HTTPConnection
        )
        conn = conn_cls(self._host, self._port, timeout=self.timeout)
        try:
            conn.request(method, target_path, body=body, headers=headers)
            resp = conn.getresponse()
            raw = resp.read().decode("utf-8", errors="replace")
            status = resp.status
        except (http.client.HTTPException, TimeoutError, OSError) as exc:
            raise BackendApiError(
                f"Connection error on {method} {path}: {exc}",
                status_code=None,
            ) from exc
        finally:
            conn.close()

        if status >= 400:
            detail = raw
            try:
                err_json = json.loads(raw)
                detail = err_json.get("error") or raw
                if "details" in err_json:
                    detail = f"{detail} ({err_json['details']})"
            except ValueError:
                pass
            raise BackendApiError(
                f"HTTP {status} on {method} {path}: {detail}",
                status_code=status,
            )

        try:
            parsed_json = json.loads(raw) if raw else {}
        except ValueError as exc:
            raise BackendApiError(
                f"Invalid JSON response on {method} {path}: {exc}",
                status_code=status,
            ) from exc

        return status, parsed_json

    def health_check(self) -> Dict[str, Any]:
        """Call GET /health."""
        _, data = self._request("GET", "/health")
        return data

    def get_current_race(self) -> Optional[Dict[str, Any]]:
        """Return active race dict, or None if backend returns 404."""
        try:
            _, data = self._request("GET", "/api/race/current")
            return data.get("race")
        except BackendApiError as exc:
            if exc.status_code == 404:
                return None
            raise

    def start_race(self, name: str, track_name: str) -> Dict[str, Any]:
        """Start a new race via POST /api/race/start."""
        _, data = self._request(
            "POST",
            "/api/race/start",
            payload={"name": name, "track_name": track_name},
        )
        return data.get("race", {})

    def ensure_active_race(
        self,
        name: str,
        track_name: str,
        auto_start: bool = True,
    ) -> Dict[str, Any]:
        """Return an existing active race or start a new one if auto_start is enabled."""
        active = self.get_current_race()
        if active is not None:
            return active
        if not auto_start:
            raise BackendApiError(
                "No active race on backend and auto_start_race is disabled.",
                status_code=404,
            )
        return self.start_race(name=name, track_name=track_name)

    def send_telemetry(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Submit a telemetry payload via POST /api/telemetry."""
        _, data = self._request("POST", "/api/telemetry", payload=payload)
        return data

    def finish_race(self) -> Dict[str, Any]:
        """Finish the active race via POST /api/race/finish."""
        _, data = self._request("POST", "/api/race/finish")
        return data

    def get_analytics_summary(self) -> Dict[str, Any]:
        """Fetch basic analytics summary via GET /api/analytics/summary."""
        _, data = self._request("GET", "/api/analytics/summary")
        return data
