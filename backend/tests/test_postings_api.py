from typing import Any

from fastapi.testclient import TestClient

from app.services.ats.base import AtsPostResult, AtsRequestError
from tests.factories import create_draft


class RecordingAdapter:
    name = "mock"

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def post_job(self, payload: dict[str, Any]) -> AtsPostResult:
        self.calls.append(payload)
        return AtsPostResult(external_id="MOCK-TEST01")


class FailingAdapter:
    name = "workday"

    def post_job(self, payload: dict[str, Any]) -> AtsPostResult:
        raise AtsRequestError("tenant rejected the requisition")


def test_post_draft_records_posting_and_moves_status(client: TestClient) -> None:
    created = create_draft(client)
    client.post(f"/api/drafts/{created['id']}/draft")

    response = client.post(f"/api/drafts/{created['id']}/post")

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["provider"] == "mock"
    assert body["external_id"].startswith("MOCK-")
    assert body["status"] == "posted"
    assert client.get(f"/api/drafts/{created['id']}").json()["status"] == "posted"


def test_post_without_version_returns_409(client: TestClient) -> None:
    created = create_draft(client)

    assert client.post(f"/api/drafts/{created['id']}/post").status_code == 409


def test_failed_posting_returns_502_and_persists_failure(client_factory, engine) -> None:
    from app.api.deps import get_ats_adapter
    from app.main import app

    app.dependency_overrides[get_ats_adapter] = lambda: FailingAdapter()
    try:
        with client_factory() as test_client:
            created = create_draft(test_client)
            test_client.post(f"/api/drafts/{created['id']}/draft")

            response = test_client.post(f"/api/drafts/{created['id']}/post")
            postings = test_client.get(f"/api/drafts/{created['id']}/postings").json()
    finally:
        app.dependency_overrides.pop(get_ats_adapter, None)

    assert response.status_code == 502
    assert "tenant rejected" in response.json()["detail"]
    assert postings[0]["status"] == "failed"
    assert "tenant rejected" in postings[0]["error"]
