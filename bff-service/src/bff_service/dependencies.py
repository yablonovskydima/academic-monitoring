from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from auth_shared import Claims, get_verified_claims

from bff_service.clients.auth_service_client import AuthServiceClient
from bff_service.clients.import_service_client import ImportServiceClient
from bff_service.clients.insights_service_client import InsightsServiceClient
from bff_service.clients.ml_service_client import MlServiceClient
from bff_service.database import get_db
from bff_service.repositories.student_contact_repository import StudentContactRepository
from bff_service.services.admin_proxy_service import AdminProxyService
from bff_service.services.audit_service import AuditService
from bff_service.services.auth_proxy_service import AuthProxyService
from bff_service.services.changes_service import ChangesService
from bff_service.services.contact_service import ContactService
from bff_service.services.directory_service import DirectoryService
from bff_service.services.group_service import GroupService
from bff_service.services.health_service import ServicesHealthService
from bff_service.services.ml_operations_service import MlOperationsService
from bff_service.services.scope_service import ScopeResolver, Viewer
from bff_service.services.student_service import StudentService

_bearer = HTTPBearer()


def get_auth_client() -> AuthServiceClient:
    return AuthServiceClient()


def get_import_client() -> ImportServiceClient:
    return ImportServiceClient()


def get_ml_client() -> MlServiceClient:
    return MlServiceClient()


def get_insights_client() -> InsightsServiceClient:
    return InsightsServiceClient()


def get_viewer(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
    claims: Claims = Depends(get_verified_claims),
    import_client: ImportServiceClient = Depends(get_import_client),
) -> Viewer:
    return Viewer(claims, ScopeResolver(import_client).resolve(claims), credentials.credentials)


def get_student_service(
    insights_client: InsightsServiceClient = Depends(get_insights_client),
    import_client: ImportServiceClient = Depends(get_import_client),
    auth_client: AuthServiceClient = Depends(get_auth_client),
    db: Session = Depends(get_db),
) -> StudentService:
    return StudentService(
        insights_client, DirectoryService(import_client), StudentContactRepository(db), AuditService(auth_client),
    )


def get_contact_service(
    import_client: ImportServiceClient = Depends(get_import_client),
    auth_client: AuthServiceClient = Depends(get_auth_client),
    db: Session = Depends(get_db),
) -> ContactService:
    return ContactService(
        StudentContactRepository(db), DirectoryService(import_client), auth_client, AuditService(auth_client),
    )


def get_changes_service(
    insights_client: InsightsServiceClient = Depends(get_insights_client),
    import_client: ImportServiceClient = Depends(get_import_client),
    auth_client: AuthServiceClient = Depends(get_auth_client),
) -> ChangesService:
    return ChangesService(insights_client, DirectoryService(import_client), AuditService(auth_client))


def get_group_service(
    insights_client: InsightsServiceClient = Depends(get_insights_client),
    import_client: ImportServiceClient = Depends(get_import_client),
    auth_client: AuthServiceClient = Depends(get_auth_client),
) -> GroupService:
    return GroupService(insights_client, auth_client, DirectoryService(import_client), AuditService(auth_client))


def get_ml_operations_service(
    ml_client: MlServiceClient = Depends(get_ml_client),
    auth_client: AuthServiceClient = Depends(get_auth_client),
) -> MlOperationsService:
    return MlOperationsService(ml_client, AuditService(auth_client))


def get_admin_proxy_service(auth_client: AuthServiceClient = Depends(get_auth_client)) -> AdminProxyService:
    return AdminProxyService(auth_client)


def get_auth_proxy_service(auth_client: AuthServiceClient = Depends(get_auth_client)) -> AuthProxyService:
    return AuthProxyService(auth_client)


def get_services_health_service(
    auth_client: AuthServiceClient = Depends(get_auth_client),
    import_client: ImportServiceClient = Depends(get_import_client),
    ml_client: MlServiceClient = Depends(get_ml_client),
    insights_client: InsightsServiceClient = Depends(get_insights_client),
) -> ServicesHealthService:
    return ServicesHealthService([auth_client, import_client, ml_client, insights_client])
