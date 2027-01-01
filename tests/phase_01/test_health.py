import pytest

from fastapi.testclient import TestClient

from src.backend.main import app


@pytest.fixture
def client():
    return TestClient(app)


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"


def test_application_name(client):
    response = client.get("/health")

    assert response.status_code == 200

    assert (
        response.json()["application"]
        == "Agentic RAG Platform"
    )


def test_application_version(client):
    response = client.get("/health")

    assert response.status_code == 200

    assert response.json()["version"] == "0.1.0"


def test_readiness_endpoint(client):
    response = client.get("/ready")

    assert response.status_code == 200

    assert response.json()["status"] == "ready"


def test_openapi_documentation(client):
    response = client.get("/openapi.json")

    assert response.status_code == 200

    assert "openapi" in response.json()