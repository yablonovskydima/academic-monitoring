from bff_service.clients.base_client import ServiceClient
from bff_service.config import ML_SERVICE_URL


class MlServiceClient(ServiceClient):
    service_name = "ml-service"

    def __init__(self, base_url: str = ML_SERVICE_URL, **kwargs):
        super().__init__(base_url, **kwargs)

    def start_job(self, job_type: str, requested_by: int | None) -> dict:
        return self._post_json(f"/{job_type}/jobs", {"requested_by": requested_by})

    def get_job(self, job_type: str, job_id: int) -> dict | None:
        return self._get_json_or_none(f"/{job_type}/jobs/{job_id}")

    def get_latest_job(self, job_type: str) -> dict | None:
        return self._get_json_or_none(f"/{job_type}/jobs/latest")

    def get_model_versions(self) -> list[dict]:
        return self._get_json("/model-versions/")
