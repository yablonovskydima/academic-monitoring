import enum
from datetime import date, datetime

from sqlalchemy import Date, Enum as SAEnum, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from bff_service.database import Base


class ContactChannel(str, enum.Enum):
    meeting = "meeting"
    call = "call"
    message = "message"
    email = "email"
    other = "other"


class StudentContact(Base):
    __tablename__ = "student_contacts"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(Integer, index=True)
    group_id: Mapped[int] = mapped_column(Integer, index=True)
    author_user_id: Mapped[int] = mapped_column(Integer, index=True)
    author_name: Mapped[str] = mapped_column(String(200))
    contacted_on: Mapped[date] = mapped_column(Date)
    channel: Mapped[ContactChannel] = mapped_column(SAEnum(ContactChannel, name="contact_channel_enum"))
    summary: Mapped[str] = mapped_column(Text)
    follow_up_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime]
