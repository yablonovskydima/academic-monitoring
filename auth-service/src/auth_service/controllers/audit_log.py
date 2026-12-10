from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from auth_service.database import get_db
from auth_service.dependencies import get_current_user, require_role
from auth_service.models.user import User, UserRoleEnum
from auth_service.schemas.audit_log import AuditLogCreate, AuditLogOut, ClientAuditEvent
from auth_service.services.audit_log_service import AuditLogService

router = APIRouter(prefix="/audit-log", tags=["audit_log"])

MAX_PAGE_SIZE = 500


@router.post("/events", response_model=AuditLogOut, status_code=status.HTTP_201_CREATED)
def record_own_event(
    data: ClientAuditEvent,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return AuditLogService(db).log(AuditLogCreate(user_id=current_user.id, **data.model_dump()))


@router.get("/", response_model=list[AuditLogOut])
def get_audit_log(
    limit: int = Query(100, ge=1, le=MAX_PAGE_SIZE),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(require_role(UserRoleEnum.admin)),
    db: Session = Depends(get_db),
):
    return AuditLogService(db).get_all(limit=limit, offset=offset)


@router.get("/by-user/{user_id}", response_model=list[AuditLogOut])
def get_audit_log_for_user(
    user_id: int,
    limit: int = Query(100, ge=1, le=MAX_PAGE_SIZE),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(require_role(UserRoleEnum.admin)),
    db: Session = Depends(get_db),
):
    return AuditLogService(db).get_by_user(user_id, limit=limit, offset=offset)


@router.get("/by-target/{target_type}/{target_id}", response_model=list[AuditLogOut])
def get_audit_log_for_target(
    target_type: str,
    target_id: int,
    limit: int = Query(100, ge=1, le=MAX_PAGE_SIZE),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(require_role(UserRoleEnum.admin)),
    db: Session = Depends(get_db),
):
    return AuditLogService(db).get_by_target(target_type, target_id, limit=limit, offset=offset)
