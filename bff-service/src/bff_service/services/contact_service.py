from auth_shared import Role

from bff_service.clients.auth_service_client import AuthServiceClient
from bff_service.models.student_contact import StudentContact
from bff_service.repositories.student_contact_repository import StudentContactRepository
from bff_service.schemas.contacts import ContactCreate, ContactOut
from bff_service.services.audit_service import AuditService
from bff_service.services.directory_service import DirectoryService
from bff_service.services.errors import ForbiddenError, NotFoundError
from bff_service.services.scope_service import Viewer
from bff_service.utils.clock import utc_now


class ContactService:
    def __init__(
        self,
        repo: StudentContactRepository,
        directory: DirectoryService,
        auth_client: AuthServiceClient,
        audit: AuditService,
    ):
        self.repo = repo
        self.directory = directory
        self.auth_client = auth_client
        self.audit = audit

    def list_for_student(self, viewer: Viewer, student_id: int) -> list[ContactOut]:
        self._visible_student(viewer, student_id)
        return [ContactOut.model_validate(contact) for contact in self.repo.list_for_student(student_id)]

    def add(self, viewer: Viewer, student_id: int, data: ContactCreate) -> ContactOut:
        if viewer.role is not Role.curator:
            raise ForbiddenError("Only curators record contacts with students")
        student = self._visible_student(viewer, student_id)

        author = self.auth_client.me(viewer.access_token)
        contact = self.repo.save(StudentContact(
            student_id=student_id,
            group_id=student["group_id"],
            author_user_id=viewer.user_id,
            author_name=f"{author['first_name']} {author['last_name']}",
            contacted_on=data.contacted_on,
            channel=data.channel,
            summary=data.summary,
            follow_up_on=data.follow_up_on,
            created_at=utc_now(),
        ))

        try:
            self.audit.record(viewer, "student_contact_added", "student", student_id, {"contact_id": contact.id})
        except Exception:
            self.repo.delete(contact)
            raise

        return ContactOut.model_validate(contact)

    def delete(self, viewer: Viewer, contact_id: int) -> None:
        contact = self.repo.get_by_id(contact_id)
        if contact is None:
            raise NotFoundError("Contact not found")
        if contact.author_user_id != viewer.user_id:
            raise ForbiddenError("Only the author can delete a contact")

        self.audit.record(viewer, "student_contact_deleted", "student", contact.student_id, {"contact_id": contact.id})
        self.repo.delete(contact)

    def _visible_student(self, viewer: Viewer, student_id: int) -> dict:
        student = self.directory.student(student_id)
        if student is None or not viewer.scope.allows(student["group_id"]):
            raise NotFoundError("Student not found")
        return student
