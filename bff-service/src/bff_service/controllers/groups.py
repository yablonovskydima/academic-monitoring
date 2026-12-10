from fastapi import APIRouter, Depends, Query

from bff_service.dependencies import get_group_service, get_viewer
from bff_service.schemas.groups import GroupOut, GroupSummariesOut
from bff_service.services.group_service import GroupService
from bff_service.services.scope_service import Viewer

router = APIRouter(prefix="/groups", tags=["groups"])


@router.get("", response_model=list[GroupOut])
def list_groups(viewer: Viewer = Depends(get_viewer), service: GroupService = Depends(get_group_service)):
    return service.list_groups(viewer)


@router.get("/summaries", response_model=GroupSummariesOut)
def group_summaries(
    group_ids: list[int] | None = Query(None),
    viewer: Viewer = Depends(get_viewer),
    service: GroupService = Depends(get_group_service),
):
    return service.summaries(viewer, group_ids)
