from fastapi import APIRouter, Depends, status

from bff_service.dependencies import get_contact_service, get_viewer
from bff_service.services.contact_service import ContactService
from bff_service.services.scope_service import Viewer

router = APIRouter(prefix="/contacts", tags=["contacts"])


@router.delete("/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(
    contact_id: int,
    viewer: Viewer = Depends(get_viewer),
    service: ContactService = Depends(get_contact_service),
):
    service.delete(viewer, contact_id)
