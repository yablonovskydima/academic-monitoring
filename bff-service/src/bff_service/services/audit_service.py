from bff_service.clients.auth_service_client import AuthServiceClient
from bff_service.services.scope_service import Viewer


class AuditService:
    def __init__(self, auth_client: AuthServiceClient):
        self.auth_client = auth_client

    def record(
        self,
        viewer: Viewer,
        action: str,
        target_type: str | None = None,
        target_id: int | None = None,
        details: dict | None = None,
    ) -> None:
        self.auth_client.record_event(viewer.access_token, action, target_type, target_id, details)
