from fastapi.testclient import TestClient

from backend.main import app


client = TestClient(app)


def test_unauthenticated_suite_listing():
    response = client.get(
        "/api/v1/admin/tests/suites"
    )

    assert response.status_code == 401


def test_unauthenticated_job_submission():
    response = client.post(
        "/api/v1/admin/tests/jobs",
        json={"suite_id": "phase_01"},
    )

    assert response.status_code == 401


def test_unapproved_suite_registry():
    from workers.testing.suite_registry import (
        get_approved_suite,
    )

    try:
        get_approved_suite("../../etc")

    except ValueError:
        return

    raise AssertionError(
        "Unapproved test suite was accepted."
    )