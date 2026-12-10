from bff_service.clients.insights_service_client import InsightsServiceClient
from bff_service.schemas.changes import ChangeOut, ChangesOut
from bff_service.services.audit_service import AuditService
from bff_service.services.directory_service import DirectoryService
from bff_service.services.scope_service import Viewer


class ChangesService:
    def __init__(self, insights_client: InsightsServiceClient, directory: DirectoryService, audit: AuditService):
        self.insights_client = insights_client
        self.directory = directory
        self.audit = audit

    def latest(self, viewer: Viewer, group_ids: list[int] | None, worsened_only: bool) -> ChangesOut:
        narrowed = viewer.scope.narrow(group_ids)
        if narrowed == []:
            return ChangesOut(run=None, items=[])

        data = self.insights_client.get_latest_changes(narrowed, worsened_only)
        students = self.directory.students_by_id(narrowed)
        groups = self.directory.groups_by_id(narrowed)

        items = [
            ChangeOut(
                student_id=change["student_id"],
                full_name=students.get(change["student_id"], {}).get("full_name"),
                group_id=change["group_id"],
                group_name=groups.get(change["group_id"], {}).get("name"),
                kind=change["kind"],
                risk_type=change.get("risk_type"),
                from_value=change["from_value"],
                to_value=change["to_value"],
                direction=change["direction"],
                text=change["text"],
            )
            for change in data["items"]
        ]

        self.audit.record(viewer, "insight_changes_viewed", details={
            "group_ids": narrowed, "student_ids": sorted({item.student_id for item in items}),
        })
        return ChangesOut(run=data["run"], items=items)
