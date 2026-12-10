from fastapi import APIRouter, Depends, HTTPException, status

from auth_shared import Role, require_verified_role

from bff_service.dependencies import get_ml_operations_service, get_viewer
from bff_service.schemas.ml import MlJobType
from bff_service.services.ml_operations_service import MlOperationsService
from bff_service.services.scope_service import Viewer

router = APIRouter(
    prefix="/ml",
    tags=["ml"],
    dependencies=[Depends(require_verified_role(Role.admin))],
)


@router.post("/{job_type}/jobs", status_code=status.HTTP_202_ACCEPTED)
def start_job(
    job_type: MlJobType,
    viewer: Viewer = Depends(get_viewer),
    service: MlOperationsService = Depends(get_ml_operations_service),
):
    return service.start_job(viewer, job_type)


@router.get("/{job_type}/jobs/latest")
def get_latest_job(job_type: MlJobType, service: MlOperationsService = Depends(get_ml_operations_service)):
    job = service.get_latest_job(job_type)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No {job_type.value} jobs yet")
    return job


@router.get("/{job_type}/jobs/{job_id}")
def get_job(job_type: MlJobType, job_id: int, service: MlOperationsService = Depends(get_ml_operations_service)):
    job = service.get_job(job_type, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{job_type.value} job not found")
    return job


@router.get("/model-versions")
def get_model_versions(service: MlOperationsService = Depends(get_ml_operations_service)):
    return service.get_model_versions()
