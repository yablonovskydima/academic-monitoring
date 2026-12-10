from auth_shared import Role

from bff_service.clients.auth_service_client import AuthServiceClient
from bff_service.clients.insights_service_client import InsightsServiceClient
from bff_service.schemas.groups import CuratorOut, GroupOut, GroupSummariesOut, GroupSummaryOut
from bff_service.services.audit_service import AuditService
from bff_service.services.directory_service import DirectoryService
from bff_service.services.scope_service import Viewer

ROLES_SEEING_CURATORS = {Role.admin, Role.dean}


class GroupService:
    def __init__(
        self,
        insights_client: InsightsServiceClient,
        auth_client: AuthServiceClient,
        directory: DirectoryService,
        audit: AuditService,
    ):
        self.insights_client = insights_client
        self.auth_client = auth_client
        self.directory = directory
        self.audit = audit

    def list_groups(self, viewer: Viewer) -> list[GroupOut]:
        group_ids = viewer.scope.narrow(None)
        if group_ids == []:
            return []

        groups = self.directory.groups_by_id(group_ids)
        curators = self._curators_by_group(viewer, group_ids) if viewer.role in ROLES_SEEING_CURATORS else None

        return [
            GroupOut(
                id=group["id"],
                name=group["name"],
                faculty_id=group["faculty_id"],
                course_year=group["course_year"],
                curators=curators.get(group["id"], []) if curators is not None else None,
                has_active_curator=(
                    any(c.is_active for c in curators.get(group["id"], [])) if curators is not None else None
                ),
            )
            for group in sorted(groups.values(), key=lambda g: g["name"])
        ]

    def summaries(self, viewer: Viewer, group_ids: list[int] | None) -> GroupSummariesOut:
        narrowed = viewer.scope.narrow(group_ids)
        if narrowed == []:
            return GroupSummariesOut(run=None, items=[])

        data = self.insights_client.get_group_summaries(narrowed)
        groups = self.directory.groups_by_id(narrowed)
        items = [
            GroupSummaryOut(
                group_id=summary["group_id"],
                group_name=groups.get(summary["group_id"], {}).get("name"),
                summary=summary,
            )
            for summary in data["items"]
        ]

        self.audit.record(viewer, "group_summaries_viewed", details={"group_ids": narrowed})
        return GroupSummariesOut(run=data["run"], items=items)

    def _curators_by_group(self, viewer: Viewer, group_ids: list[int] | None) -> dict[int, list[CuratorOut]]:
        by_group: dict[int, list[CuratorOut]] = {}
        for assignment in self.auth_client.get_group_curators(viewer.access_token, group_ids):
            by_group.setdefault(assignment["group_id"], []).append(CuratorOut(
                user_id=assignment["user_id"],
                first_name=assignment["first_name"],
                last_name=assignment["last_name"],
                is_active=assignment["is_active"],
            ))
        return by_group
