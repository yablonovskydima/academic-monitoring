from bff_service.clients.ml_service_client import MlServiceClient
from bff_service.schemas.ml import MlJobType
from bff_service.services.audit_service import AuditService
from bff_service.services.scope_service import Viewer


class MlOperationsService:
    def __init__(self, ml_client: MlServiceClient, audit: AuditService):
        self.ml_client = ml_client
        self.audit = audit

    def start_job(self, viewer: Viewer, job_type: MlJobType) -> dict:
        job = self.ml_client.start_job(job_type.value, viewer.user_id)
        self.audit.record(viewer, "ml_job_started", "ml_job", job["id"], {"job_type": job_type.value})
        return job

    def get_job(self, job_type: MlJobType, job_id: int) -> dict | None:
        return self.ml_client.get_job(job_type.value, job_id)

    def get_latest_job(self, job_type: MlJobType) -> dict | None:
        return self.ml_client.get_latest_job(job_type.value)

    def get_model_versions(self) -> list[dict]:
        return self.ml_client.get_model_versions()
