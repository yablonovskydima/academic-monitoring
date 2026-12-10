from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from bff_service.clients.base_client import DownstreamError, ServiceUnavailable
from bff_service.config import BFF_SERVICE_PORT
from bff_service.controllers import admin, auth, changes, contacts, groups, health, ml, students
from bff_service.database import init_db
from bff_service.services.errors import ForbiddenError, NotFoundError


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="BFF Service", lifespan=lifespan)
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(students.router)
app.include_router(contacts.router)
app.include_router(changes.router)
app.include_router(groups.router)
app.include_router(ml.router)
app.include_router(admin.router)


@app.exception_handler(ServiceUnavailable)
def service_unavailable_handler(request: Request, exc: ServiceUnavailable):
    return JSONResponse(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, content={"detail": str(exc)})


@app.exception_handler(DownstreamError)
def downstream_error_handler(request: Request, exc: DownstreamError):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.exception_handler(NotFoundError)
def not_found_handler(request: Request, exc: NotFoundError):
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)})


@app.exception_handler(ForbiddenError)
def forbidden_handler(request: Request, exc: ForbiddenError):
    return JSONResponse(status_code=status.HTTP_403_FORBIDDEN, content={"detail": str(exc)})


def run():
    uvicorn.run("bff_service.main:app", host="0.0.0.0", port=BFF_SERVICE_PORT, reload=True)


if __name__ == "__main__":
    run()
