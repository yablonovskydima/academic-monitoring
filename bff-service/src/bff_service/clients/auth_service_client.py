from typing import Any

from bff_service.clients.base_client import ServiceClient, bearer
from bff_service.config import AUTH_SERVICE_URL


class AuthServiceClient(ServiceClient):
    service_name = "auth-service"

    def __init__(self, base_url: str = AUTH_SERVICE_URL, **kwargs):
        super().__init__(base_url, **kwargs)

    def login(self, login: str, password: str) -> dict:
        return self._post_json("/auth/login", {"login": login, "password": password})

    def refresh(self, refresh_token: str) -> dict:
        return self._post_json("/auth/refresh", {"refresh_token": refresh_token})

    def logout(self, refresh_token: str) -> None:
        self._post_json("/auth/logout", {"refresh_token": refresh_token})

    def me(self, access_token: str) -> dict:
        return self._get_json("/auth/me", headers=bearer(access_token))

    def record_event(
        self,
        access_token: str,
        action: str,
        target_type: str | None = None,
        target_id: int | None = None,
        details: dict | None = None,
    ) -> dict:
        return self._post_json(
            "/audit-log/events",
            {"action": action, "target_type": target_type, "target_id": target_id, "details": details},
            headers=bearer(access_token),
        )

    def get_group_curators(self, access_token: str, group_ids: list[int] | None) -> list[dict]:
        params = {"group_ids": group_ids} if group_ids is not None else None
        return self._get_json("/curator-assignments/", params=params, headers=bearer(access_token))

    def forward(
        self, access_token: str, method: str, path: str, params: dict | None = None, json: Any = None,
    ) -> tuple[int, Any]:
        response = self._request(method, path, params=params, json=json, headers=bearer(access_token))
        return response.status_code, response.json() if response.content else None
