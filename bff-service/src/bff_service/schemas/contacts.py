from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bff_service.models.student_contact import ContactChannel


class ContactCreate(BaseModel):
    contacted_on: date
    channel: ContactChannel
    summary: str = Field(min_length=1, max_length=2000)
    follow_up_on: date | None = None

    @model_validator(mode="after")
    def _dates_make_sense(self) -> "ContactCreate":
        if self.contacted_on > date.today():
            raise ValueError("contacted_on cannot be in the future")
        if self.follow_up_on is not None and self.follow_up_on < self.contacted_on:
            raise ValueError("follow_up_on cannot be before contacted_on")
        return self


class ContactOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    group_id: int
    author_user_id: int
    author_name: str
    contacted_on: date
    channel: ContactChannel
    summary: str
    follow_up_on: date | None
    created_at: datetime
