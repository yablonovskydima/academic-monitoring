from fastapi import APIRouter, Depends

from bff_service.dependencies import get_services_health_service
from bff_service.services.health_service import ServicesHealthService

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
def health():
    return {"status": "ok"}


@router.get("/services")
def services_health(service: ServicesHealthService = Depends(get_services_health_service)):
    return service.check()
