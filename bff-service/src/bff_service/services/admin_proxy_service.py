import re
from typing import Any

from bff_service.clients.auth_service_client import AuthServiceClient
from bff_service.services.errors import NotFoundError
from bff_service.services.scope_service import Viewer

ADMIN_AUTH_RESOURCES = {"users", "curator-assignments", "dean-assignments", "audit-log"}
_SEGMENT = re.compile(r"^[A-Za-z0-9_-]+$")


class AdminProxyService:
    def __init__(self, auth_client: AuthServiceClient):
        self.auth_client = auth_client

    def forward(
        self, viewer: Viewer, method: str, path: str, params: dict | None, body: Any,
    ) -> tuple[int, Any]:
        segments = [segment for segment in path.split("/") if segment]
        if not segments or segments[0] not in ADMIN_AUTH_RESOURCES or not all(_SEGMENT.match(s) for s in segments):
            raise NotFoundError("Unknown admin resource")

        downstream_path = "/" + "/".join(segments) + ("/" if len(segments) == 1 else "")
        return self.auth_client.forward(viewer.access_token, method, downstream_path, params, body)
