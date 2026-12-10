from typing import Any

import httpx

from bff_service.config import DOWNSTREAM_TIMEOUT_SECONDS


class ServiceUnavailable(Exception):
    def __init__(self, service_name: str):
        super().__init__(f"{service_name} is unavailable")
        self.service_name = service_name


class DownstreamError(Exception):
    def __init__(self, service_name: str, status_code: int, detail: Any):
        super().__init__(f"{service_name} answered {status_code}: {detail}")
        self.service_name = service_name
        self.status_code = status_code
        self.detail = detail


class ServiceClient:
    service_name = "service"

    def __init__(self, base_url: str, timeout: float = DOWNSTREAM_TIMEOUT_SECONDS):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def health(self) -> bool:
        try:
            self._request("GET", "/health")
        except (ServiceUnavailable, DownstreamError):
            return False
        return True

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict | None = None,
        json: Any = None,
        headers: dict | None = None,
    ) -> httpx.Response:
        try:
            response = httpx.request(
                method, f"{self.base_url}{path}", params=params, json=json, headers=headers, timeout=self.timeout,
            )
        except httpx.TransportError:
            raise ServiceUnavailable(self.service_name)

        if response.status_code >= 500:
            raise ServiceUnavailable(self.service_name)
        if response.status_code >= 400:
            raise DownstreamError(self.service_name, response.status_code, _detail(response))
        return response

    def _get_json(self, path: str, **kwargs) -> Any:
        return self._request("GET", path, **kwargs).json()

    def _get_json_or_none(self, path: str, **kwargs) -> Any | None:
        try:
            return self._get_json(path, **kwargs)
        except DownstreamError as e:
            if e.status_code == 404:
                return None
            raise

    def _post_json(self, path: str, json: Any = None, **kwargs) -> Any:
        response = self._request("POST", path, json=json, **kwargs)
        return response.json() if response.content else None


def _detail(response: httpx.Response) -> Any:
    try:
        body = response.json()
    except ValueError:
        return response.text
    return body.get("detail", body) if isinstance(body, dict) else body


def bearer(access_token: str) -> dict:
    return {"Authorization": f"Bearer {access_token}"}
