from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from bff_service.models.student_contact import StudentContact


class StudentContactRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, contact_id: int) -> StudentContact | None:
        return self.session.get(StudentContact, contact_id)

    def list_for_student(self, student_id: int) -> list[StudentContact]:
        return list(self.session.scalars(
            select(StudentContact)
            .where(StudentContact.student_id == student_id)
            .order_by(StudentContact.contacted_on.desc(), StudentContact.id.desc())
        ).all())

    def last_contact_dates(self, student_ids: list[int]) -> dict[int, date]:
        if not student_ids:
            return {}
        rows = self.session.execute(
            select(StudentContact.student_id, func.max(StudentContact.contacted_on))
            .where(StudentContact.student_id.in_(student_ids))
            .group_by(StudentContact.student_id)
        ).all()
        return {student_id: last for student_id, last in rows}

    def save(self, contact: StudentContact) -> StudentContact:
        self.session.add(contact)
        self.session.commit()
        self.session.refresh(contact)
        return contact

    def delete(self, contact: StudentContact) -> None:
        self.session.delete(contact)
        self.session.commit()
