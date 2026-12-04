from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api.routes import home


@pytest.fixture
def client() -> Iterator[TestClient]:
    app = FastAPI()
    app.include_router(home.router, prefix="/api/v1")
    with TestClient(app) as test_client:
        yield test_client


def test_home_rejects_missing_bearer_token(client: TestClient) -> None:
    response = client.get("/api/v1/home")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.json()["detail"] == "Authentication token is required"


def test_home_rejects_invalid_bearer_token(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def reject_token(_token: str) -> dict[str, object]:
        raise ValueError("invalid token")

    monkeypatch.setattr(home, "verify_firebase_token", reject_token)

    response = client.get(
        "/api/v1/home", headers={"Authorization": "Bearer invalid-token"}
    )

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.json()["detail"] == "Invalid or expired authentication token"


def test_home_returns_verified_user(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        home,
        "verify_firebase_token",
        lambda _token: {"uid": "user-123", "email": "user@example.com"},
    )

    response = client.get("/api/v1/home", headers={"Authorization": "Bearer valid"})

    assert response.status_code == 200
    assert response.json() == {
        "message": "Welcome to NyayaAI",
        "user": {"uid": "user-123", "email": "user@example.com"},
    }
