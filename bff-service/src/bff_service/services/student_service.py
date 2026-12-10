from bff_service.clients.insights_service_client import InsightsServiceClient
from bff_service.repositories.student_contact_repository import StudentContactRepository
from bff_service.schemas.contacts import ContactOut
from bff_service.schemas.students import (
    RiskLevelOut, StudentCardOut, StudentFilters, StudentListItemOut, StudentListOut, StudentProfileOut,
)
from bff_service.services.attention import attention_level, attention_rank
from bff_service.services.audit_service import AuditService
from bff_service.services.directory_service import DirectoryService
from bff_service.services.errors import NotFoundError
from bff_service.services.scope_service import Viewer

INSIGHTS_PAGE_SIZE = 500
CARD_HISTORY_LIMIT = 10
CARD_CHANGES_LIMIT = 20


class StudentService:
    def __init__(
        self,
        insights_client: InsightsServiceClient,
        directory: DirectoryService,
        contacts: StudentContactRepository,
        audit: AuditService,
    ):
        self.insights_client = insights_client
        self.directory = directory
        self.contacts = contacts
        self.audit = audit

    def list_students(self, viewer: Viewer, filters: StudentFilters, limit: int, offset: int) -> StudentListOut:
        group_ids = viewer.scope.narrow(filters.group_ids)
        if group_ids == []:
            return StudentListOut(run=None, total=0, items=[])

        run, insights = self._current_insights(group_ids)
        worsened = self._worsened_student_ids(group_ids) if filters.worsened_only else None
        students = self.directory.students_by_id(group_ids)
        groups = self.directory.groups_by_id(group_ids)
        last_contacts = self.contacts.last_contact_dates([item["student_id"] for item in insights])

        ranked = []
        for item in insights:
            rank = attention_rank(item)
            row = StudentListItemOut(
                student_id=item["student_id"],
                full_name=students.get(item["student_id"], {}).get("full_name"),
                group_id=item["group_id"],
                group_name=groups.get(item["group_id"], {}).get("name"),
                index_value=item["index_value"],
                index_category=item["index_category"],
                headline=item["headline"],
                attention=attention_level(rank),
                risks=[RiskLevelOut(risk_type=r["risk_type"], level=r["level"]) for r in item.get("risks", [])],
                last_contact_on=last_contacts.get(item["student_id"]),
            )
            if _matches(row, filters, worsened):
                ranked.append((rank, row.index_value, row.student_id, row))

        ranked.sort(key=lambda entry: entry[:3])
        page = [row for *_, row in ranked[offset:offset + limit]]

        self.audit.record(viewer, "student_list_viewed", details={
            "group_ids": group_ids, "student_ids": [row.student_id for row in page],
        })
        return StudentListOut(run=run, total=len(ranked), items=page)

    def get_card(self, viewer: Viewer, student_id: int) -> StudentCardOut:
        student = self.directory.student(student_id)
        if student is None or not viewer.scope.allows(student["group_id"]):
            raise NotFoundError("Student not found")

        insight = self.insights_client.get_student_card(student_id)
        history = self.insights_client.get_student_history(student_id, CARD_HISTORY_LIMIT)
        changes = self.insights_client.get_student_changes(student_id, CARD_CHANGES_LIMIT)
        group = self.directory.group(student["group_id"])
        contacts = self.contacts.list_for_student(student_id)

        self.audit.record(viewer, "student_insight_viewed", "student", student_id, {
            "insight_run_id": insight["run_id"] if insight else None,
        })
        return StudentCardOut(
            student=StudentProfileOut(
                id=student["id"],
                full_name=student["full_name"],
                email=student["email"],
                study_mode=student["study_mode"],
                group_id=student["group_id"],
                group_name=group["name"] if group else None,
            ),
            insight=insight,
            history=history,
            changes=changes,
            contacts=[ContactOut.model_validate(contact) for contact in contacts],
        )

    def _current_insights(self, group_ids: list[int] | None) -> tuple[dict | None, list[dict]]:
        items: list[dict] = []
        while True:
            page = self.insights_client.get_current_students(
                group_ids=group_ids, limit=INSIGHTS_PAGE_SIZE, offset=len(items),
            )
            items.extend(page["items"])
            if not page["items"] or len(items) >= page["total"]:
                return page["run"], items

    def _worsened_student_ids(self, group_ids: list[int] | None) -> set[int]:
        changes = self.insights_client.get_latest_changes(group_ids, worsened_only=True)
        return {change["student_id"] for change in changes["items"]}


def _matches(row: StudentListItemOut, filters: StudentFilters, worsened: set[int] | None) -> bool:
    if filters.category is not None and row.index_category != filters.category.value:
        return False
    if filters.risk_type is not None and not any(
        risk.risk_type == filters.risk_type.value and risk.level == "high" for risk in row.risks
    ):
        return False
    if filters.attention is not None and row.attention is not filters.attention:
        return False
    if worsened is not None and row.student_id not in worsened:
        return False
    if filters.search and filters.search.casefold() not in (row.full_name or "").casefold():
        return False
    return True
