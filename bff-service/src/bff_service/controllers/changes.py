from fastapi import APIRouter, Depends, Query

from bff_service.dependencies import get_changes_service, get_viewer
from bff_service.schemas.changes import ChangesOut
from bff_service.services.changes_service import ChangesService
from bff_service.services.scope_service import Viewer

router = APIRouter(prefix="/changes", tags=["changes"])


@router.get("", response_model=ChangesOut)
def latest_changes(
    group_ids: list[int] | None = Query(None),
    worsened_only: bool = True,
    viewer: Viewer = Depends(get_viewer),
    service: ChangesService = Depends(get_changes_service),
):
    return service.latest(viewer, group_ids, worsened_only)
