from typing import Any

from pydantic import BaseModel


class CuratorOut(BaseModel):
    user_id: int
    first_name: str
    last_name: str
    is_active: bool


class GroupOut(BaseModel):
    id: int
    name: str
    faculty_id: int
    course_year: int
    curators: list[CuratorOut] | None
    has_active_curator: bool | None


class GroupSummaryOut(BaseModel):
    group_id: int
    group_name: str | None
    summary: dict[str, Any]


class GroupSummariesOut(BaseModel):
    run: dict[str, Any] | None
    items: list[GroupSummaryOut]
