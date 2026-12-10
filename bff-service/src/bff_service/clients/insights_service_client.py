from bff_service.clients.base_client import ServiceClient
from bff_service.config import INSIGHTS_SERVICE_URL


class InsightsServiceClient(ServiceClient):
    service_name = "insights-service"

    def __init__(self, base_url: str = INSIGHTS_SERVICE_URL, **kwargs):
        super().__init__(base_url, **kwargs)

    def get_current_students(
        self,
        group_ids: list[int] | None = None,
        student_ids: list[int] | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict:
        params: dict = {"limit": limit, "offset": offset}
        if group_ids is not None:
            params["group_ids"] = group_ids
        if student_ids is not None:
            params["student_ids"] = student_ids
        return self._get_json("/student-insights/current", params=params)

    def get_student_card(self, student_id: int) -> dict | None:
        return self._get_json_or_none(f"/student-insights/{student_id}")

    def get_student_history(self, student_id: int, limit: int = 20) -> list[dict]:
        return self._get_json(f"/student-insights/{student_id}/history", params={"limit": limit})

    def get_student_changes(self, student_id: int, limit: int = 50) -> list[dict]:
        return self._get_json(f"/student-insights/{student_id}/changes", params={"limit": limit})

    def get_latest_changes(self, group_ids: list[int] | None = None, worsened_only: bool = False) -> dict:
        params: dict = {"worsened_only": worsened_only}
        if group_ids is not None:
            params["group_ids"] = group_ids
        return self._get_json("/insight-changes/latest", params=params)

    def get_group_summaries(self, group_ids: list[int] | None = None) -> dict:
        params = {"group_ids": group_ids} if group_ids is not None else None
        return self._get_json("/group-summaries/latest", params=params)
