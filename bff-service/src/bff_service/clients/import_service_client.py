from bff_service.clients.base_client import ServiceClient
from bff_service.config import IMPORT_SERVICE_URL


class ImportServiceClient(ServiceClient):
    service_name = "import-service"

    def __init__(self, base_url: str = IMPORT_SERVICE_URL, **kwargs):
        super().__init__(base_url, **kwargs)

    def get_student(self, student_id: int) -> dict | None:
        return self._get_json_or_none(f"/students/{student_id}")

    def get_students(self) -> list[dict]:
        return self._get_json("/students/")

    def get_students_by_group(self, group_id: int) -> list[dict]:
        return self._get_json(f"/students/by-group/{group_id}")

    def get_group(self, group_id: int) -> dict | None:
        return self._get_json_or_none(f"/groups/{group_id}")

    def get_groups(self) -> list[dict]:
        return self._get_json("/groups/")
