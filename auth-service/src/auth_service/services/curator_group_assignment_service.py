from auth_shared import AuthEvent
from sqlalchemy.orm import Session

from auth_service.clients.import_service_client import ImportServiceClient
from auth_service.models.curator_group_assignment import CuratorGroupAssignment
from auth_service.repositories.curator_group_assignment_repository import CuratorGroupAssignmentRepository
from auth_service.schemas.audit_log import AuditLogCreate
from auth_service.schemas.curator_group_assignment import GroupCuratorOut
from auth_service.services.audit_log_service import AuditLogService
from auth_service.utils import events


class CuratorGroupAssignmentService:
    def __init__(self, db: Session, import_client: ImportServiceClient | None = None):
        self.repo = CuratorGroupAssignmentRepository(db)
        self.audit_log_service = AuditLogService(db)
        self.import_client = import_client or ImportServiceClient()

    def get_by_id(self, assignment_id: int) -> CuratorGroupAssignment | None:
        return self.repo.get_by_id(assignment_id)

    def get_group_ids_for_user(self, user_id: int) -> list[int]:
        return [a.group_id for a in self.repo.get_by_user(user_id)]

    def get_curators_of_groups(self, group_ids: list[int] | None) -> list[GroupCuratorOut]:
        return [
            GroupCuratorOut(
                assignment_id=assignment.id,
                group_id=assignment.group_id,
                user_id=assignment.user_id,
                first_name=assignment.curator.first_name,
                last_name=assignment.curator.last_name,
                is_active=assignment.curator.is_active,
            )
            for assignment in self.repo.get_by_groups(group_ids)
        ]

    def assign_self(self, user_id: int, group_id: int) -> CuratorGroupAssignment:
        if self.import_client.get_group(group_id) is None:
            raise ValueError(f"Group {group_id} does not exist in import-service")

        if self.repo.exists(user_id, group_id):
            raise ValueError(f"User {user_id} is already assigned to group {group_id}")

        assignment = self.repo.save(CuratorGroupAssignment(user_id=user_id, group_id=group_id))

        self.audit_log_service.log(AuditLogCreate(
            user_id=user_id,
            action="curator_group_assignment_created",
            target_type="group",
            target_id=group_id,
        ))

        events.publish_event(AuthEvent.user_scopes_changed, {"user_id": user_id})

        return assignment

    def remove(self, actor_user_id: int, assignment_id: int) -> bool:
        assignment = self.repo.get_by_id(assignment_id)
        if assignment is None:
            return False

        group_id = assignment.group_id
        owner_id = assignment.user_id
        self.repo.delete(assignment_id)

        self.audit_log_service.log(AuditLogCreate(
            user_id=actor_user_id,
            action="curator_group_assignment_removed",
            target_type="group",
            target_id=group_id,
            details={"curator_user_id": owner_id},
        ))

        events.publish_event(AuthEvent.user_scopes_changed, {"user_id": owner_id})

        return True
