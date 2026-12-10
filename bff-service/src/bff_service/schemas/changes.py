from typing import Any

from pydantic import BaseModel


class ChangeOut(BaseModel):
    student_id: int
    full_name: str | None
    group_id: int
    group_name: str | None
    kind: str
    risk_type: str | None
    from_value: str
    to_value: str
    direction: str
    text: str


class ChangesOut(BaseModel):
    run: dict[str, Any] | None
    items: list[ChangeOut]
