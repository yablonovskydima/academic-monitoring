import os

for _name, _value in {
    "DB_USER_BFF_SERVICE": "test",
    "DB_PASSWORD_BFF_SERVICE": "test",
    "DB_HOST_BFF_SERVICE": "localhost",
    "DB_PORT_BFF_SERVICE": "5436",
    "DB_NAME_BFF_SERVICE": "test",
    "AUTH_SERVICE_URL": "http://auth.test",
    "IMPORT_SERVICE_URL": "http://import.test",
    "ML_SERVICE_URL": "http://ml.test",
    "INSIGHTS_SERVICE_URL": "http://insights.test",
    "JWT_SECRET_KEY": "test-secret-key-that-is-long-enough-for-hs256",
}.items():
    os.environ.setdefault(_name, _value)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from auth_shared import Claims, Role, get_verified_claims  # noqa: E402

from bff_service.database import Base, get_db  # noqa: E402
from bff_service.dependencies import (  # noqa: E402
    get_auth_client, get_import_client, get_insights_client, get_ml_client,
)
from bff_service.main import app  # noqa: E402
from bff_fakes import FakeAuth, FakeImport, FakeInsights, FakeMl  # noqa: E402

TOKEN_HEADERS = {"Authorization": "Bearer test-token"}


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False, autocommit=False)()
    yield session
    session.close()


@pytest.fixture()
def fakes(db_session):
    import_client, insights, auth, ml = FakeImport(), FakeInsights(), FakeAuth(), FakeMl()
    app.dependency_overrides.update({
        get_import_client: lambda: import_client,
        get_insights_client: lambda: insights,
        get_auth_client: lambda: auth,
        get_ml_client: lambda: ml,
        get_db: lambda: db_session,
    })
    yield type("Fakes", (), {"import_client": import_client, "insights": insights, "auth": auth, "ml": ml})
    app.dependency_overrides.clear()


@pytest.fixture()
def client(fakes):
    return TestClient(app)


@pytest.fixture()
def as_user():
    def _as(role: Role, user_id: int = 7, group_ids=(), faculty_ids=()) -> dict:
        claims = Claims(
            user_id=user_id, role=role, group_ids=list(group_ids), faculty_ids=list(faculty_ids), session_id=1,
        )
        app.dependency_overrides[get_verified_claims] = lambda: claims
        return TOKEN_HEADERS
    return _as
