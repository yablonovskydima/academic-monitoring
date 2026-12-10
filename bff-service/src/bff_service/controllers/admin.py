from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.responses import JSONResponse

from auth_shared import Role, require_verified_role

from bff_service.dependencies import get_admin_proxy_service, get_viewer
from bff_service.services.admin_proxy_service import AdminProxyService
from bff_service.services.scope_service import Viewer

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(require_verified_role(Role.admin))],
)


@router.get("/auth/{path:path}")
@router.post("/auth/{path:path}")
@router.patch("/auth/{path:path}")
@router.delete("/auth/{path:path}")
async def forward_to_auth_service(
    path: str,
    request: Request,
    viewer: Viewer = Depends(get_viewer),
    service: AdminProxyService = Depends(get_admin_proxy_service),
):
    body = await request.json() if await request.body() else None
    status_code, payload = service.forward(viewer, request.method, path, dict(request.query_params), body)
    if status_code == status.HTTP_204_NO_CONTENT or payload is None:
        return Response(status_code=status_code)
    return JSONResponse(status_code=status_code, content=payload)
