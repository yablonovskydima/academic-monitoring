from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from bff_service.dependencies import get_auth_proxy_service
from bff_service.schemas.auth import LoginRequest, LogoutRequest, RefreshRequest, TokenPair
from bff_service.services.auth_proxy_service import AuthProxyService

router = APIRouter(prefix="/auth", tags=["auth"])

_bearer = HTTPBearer()


@router.post("/login", response_model=TokenPair)
def login(data: LoginRequest, service: AuthProxyService = Depends(get_auth_proxy_service)):
    return service.login(data.login, data.password)


@router.post("/refresh", response_model=TokenPair)
def refresh(data: RefreshRequest, service: AuthProxyService = Depends(get_auth_proxy_service)):
    return service.refresh(data.refresh_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(data: LogoutRequest, service: AuthProxyService = Depends(get_auth_proxy_service)):
    service.logout(data.refresh_token)


@router.get("/me")
def me(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
    service: AuthProxyService = Depends(get_auth_proxy_service),
):
    return service.me(credentials.credentials)
