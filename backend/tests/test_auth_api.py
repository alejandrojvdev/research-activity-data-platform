from __future__ import annotations

from datetime import UTC, datetime

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app_api.auth import router as auth_router


class FakeCursor:
    def __init__(self, rows: list[dict]):
        self._rows = rows

    def fetchone(self) -> dict | None:
        return self._rows[0] if self._rows else None


class FakeAuthConnection:
    def __init__(self) -> None:
        self.users: list[dict] = []
        self.next_id = 1

    def execute(self, query: str, params: tuple | None = None) -> FakeCursor:
        compact_query = " ".join(query.split())
        if compact_query.startswith("SELECT id, email") and "WHERE email = %s" in compact_query:
            email = params[0] if params else None
            return FakeCursor([user for user in self.users if user["email"] == email])
        if compact_query.startswith("SELECT id, email") and "WHERE id = %s" in compact_query:
            user_id = params[0] if params else None
            return FakeCursor([user for user in self.users if user["id"] == user_id])
        if compact_query.startswith("INSERT INTO app_user"):
            email, hashed_password, full_name, role = params
            now = datetime(2026, 1, 1, tzinfo=UTC)
            user = {
                "id": self.next_id,
                "email": email,
                "full_name": full_name,
                "hashed_password": hashed_password,
                "role": role,
                "is_active": True,
                "created_at": now,
                "updated_at": now,
            }
            self.next_id += 1
            self.users.append(user)
            return FakeCursor([{key: value for key, value in user.items() if key != "hashed_password"}])
        raise AssertionError(f"Consulta no esperada: {compact_query}")


@pytest.fixture(autouse=True)
def fixed_auth_settings():
    previous = (
        auth_router.settings.auth_restrict_domains,
        auth_router.settings.auth_allowed_domains,
        auth_router.settings.jwt_secret_key,
        auth_router.settings.jwt_algorithm,
        auth_router.settings.jwt_expire_minutes,
    )
    object.__setattr__(auth_router.settings, "auth_restrict_domains", True)
    object.__setattr__(auth_router.settings, "auth_allowed_domains", "inf.uc3m.es")
    object.__setattr__(auth_router.settings, "jwt_secret_key", "test-secret-test-secret-test-secret")
    object.__setattr__(auth_router.settings, "jwt_algorithm", "HS256")
    object.__setattr__(auth_router.settings, "jwt_expire_minutes", 480)
    yield
    object.__setattr__(auth_router.settings, "auth_restrict_domains", previous[0])
    object.__setattr__(auth_router.settings, "auth_allowed_domains", previous[1])
    object.__setattr__(auth_router.settings, "jwt_secret_key", previous[2])
    object.__setattr__(auth_router.settings, "jwt_algorithm", previous[3])
    object.__setattr__(auth_router.settings, "jwt_expire_minutes", previous[4])


def _client_for(conn: FakeAuthConnection) -> TestClient:
    app = FastAPI()
    app.include_router(auth_router.router)
    app.dependency_overrides[auth_router.get_connection] = lambda: conn
    return TestClient(app)


def _register_payload(email: str = "usuario@inf.uc3m.es", password: str = "contrasena-segura") -> dict[str, str]:
    return {"email": email, "password": password, "full_name": "Nombre Apellido"}


def test_register_creates_user_with_hashed_password_and_default_role() -> None:
    conn = FakeAuthConnection()
    client = _client_for(conn)

    response = client.post("/auth/register", json=_register_payload())

    assert response.status_code == 201
    assert response.json()["email"] == "usuario@inf.uc3m.es"
    assert response.json()["role"] == "investigador"
    assert "hashed_password" not in response.json()
    assert conn.users[0]["hashed_password"] != "contrasena-segura"


def test_register_rejects_non_allowed_domain() -> None:
    client = _client_for(FakeAuthConnection())

    response = client.post("/auth/register", json=_register_payload(email="usuario@uc3m.es"))

    assert response.status_code == 400
    assert "dominio permitido" in response.json()["detail"]


def test_login_success_and_failure() -> None:
    conn = FakeAuthConnection()
    client = _client_for(conn)
    client.post("/auth/register", json=_register_payload())

    success = client.post("/auth/login", json={"email": "usuario@inf.uc3m.es", "password": "contrasena-segura"})
    failure = client.post("/auth/login", json={"email": "usuario@inf.uc3m.es", "password": "incorrecta"})

    assert success.status_code == 200
    assert success.json()["token_type"] == "bearer"
    assert success.json()["access_token"]
    assert success.json()["user"]["email"] == "usuario@inf.uc3m.es"
    assert failure.status_code == 401


def test_me_requires_token_and_returns_current_user() -> None:
    conn = FakeAuthConnection()
    client = _client_for(conn)
    client.post("/auth/register", json=_register_payload())
    login = client.post("/auth/login", json={"email": "usuario@inf.uc3m.es", "password": "contrasena-segura"})
    token = login.json()["access_token"]

    without_token = client.get("/auth/me")
    with_token = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert without_token.status_code == 401
    assert with_token.status_code == 200
    assert with_token.json()["email"] == "usuario@inf.uc3m.es"
