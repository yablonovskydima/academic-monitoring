import enum
from datetime import date
from typing import Any

from pydantic import BaseModel

from bff_service.schemas.contacts import ContactOut


class AttentionLevel(str, enum.Enum):
    urgent = "urgent"
    watch = "watch"
    ok = "ok"


class IndexCategory(str, enum.Enum):
    high = "high"
    medium = "medium"
    low = "low"


class RiskType(str, enum.Enum):
    expulsion = "expulsion"
    academic_debt = "academic_debt"
    exam_admission_denial = "exam_admission_denial"


class StudentFilters(BaseModel):
    group_ids: list[int] | None = None
    category: IndexCategory | None = None
    risk_type: RiskType | None = None
    attention: AttentionLevel | None = None
    worsened_only: bool = False
    search: str | None = None


class RiskLevelOut(BaseModel):
    risk_type: str
    level: str


class StudentListItemOut(BaseModel):
    student_id: int
    full_name: str | None
    group_id: int
    group_name: str | None
    index_value: float
    index_category: str
    headline: str
    attention: AttentionLevel
    risks: list[RiskLevelOut]
    last_contact_on: date | None


class StudentListOut(BaseModel):
    run: dict[str, Any] | None
    total: int
    items: list[StudentListItemOut]


class StudentProfileOut(BaseModel):
    id: int
    full_name: str
    email: str
    study_mode: str
    group_id: int
    group_name: str | None


class StudentCardOut(BaseModel):
    student: StudentProfileOut
    insight: dict[str, Any] | None
    history: list[dict[str, Any]]
    changes: list[dict[str, Any]]
    contacts: list[ContactOut]
