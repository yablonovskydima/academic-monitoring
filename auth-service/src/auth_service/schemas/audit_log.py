from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

ClientAuditAction = Literal[
    "student_list_viewed",
    "student_insight_viewed",
    "insight_changes_viewed",
    "group_summaries_viewed",
    "student_contact_added",
    "student_contact_deleted",
    "ml_job_started",
]


class ClientAuditEvent(BaseModel):
    action: ClientAuditAction
    target_type: str | None = None
    target_id: int | None = None
    details: dict | None = None


class AuditLogCreate(BaseModel):
    user_id: int | None = None
    action: str
    target_type: str | None = None
    target_id: int | None = None
    details: dict | None = None


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None
    action: str
    target_type: str | None
    target_id: int | None
    details: dict | None
    created_at: datetime
