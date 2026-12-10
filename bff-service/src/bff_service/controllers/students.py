from fastapi import APIRouter, Depends, Query, status

from bff_service.dependencies import get_contact_service, get_student_service, get_viewer
from bff_service.schemas.contacts import ContactCreate, ContactOut
from bff_service.schemas.students import (
    AttentionLevel, IndexCategory, RiskType, StudentCardOut, StudentFilters, StudentListOut,
)
from bff_service.services.contact_service import ContactService
from bff_service.services.scope_service import Viewer
from bff_service.services.student_service import StudentService

router = APIRouter(prefix="/students", tags=["students"])


@router.get("", response_model=StudentListOut)
def list_students(
    group_ids: list[int] | None = Query(None),
    category: IndexCategory | None = None,
    risk_type: RiskType | None = None,
    attention: AttentionLevel | None = None,
    worsened_only: bool = False,
    search: str | None = Query(None, max_length=100),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    viewer: Viewer = Depends(get_viewer),
    service: StudentService = Depends(get_student_service),
):
    filters = StudentFilters(
        group_ids=group_ids,
        category=category,
        risk_type=risk_type,
        attention=attention,
        worsened_only=worsened_only,
        search=search,
    )
    return service.list_students(viewer, filters, limit, offset)


@router.get("/{student_id}", response_model=StudentCardOut)
def get_student_card(
    student_id: int,
    viewer: Viewer = Depends(get_viewer),
    service: StudentService = Depends(get_student_service),
):
    return service.get_card(viewer, student_id)


@router.get("/{student_id}/contacts", response_model=list[ContactOut])
def list_contacts(
    student_id: int,
    viewer: Viewer = Depends(get_viewer),
    service: ContactService = Depends(get_contact_service),
):
    return service.list_for_student(viewer, student_id)


@router.post("/{student_id}/contacts", response_model=ContactOut, status_code=status.HTTP_201_CREATED)
def add_contact(
    student_id: int,
    data: ContactCreate,
    viewer: Viewer = Depends(get_viewer),
    service: ContactService = Depends(get_contact_service),
):
    return service.add(viewer, student_id, data)
