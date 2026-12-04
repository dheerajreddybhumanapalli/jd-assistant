from fastapi.testclient import TestClient

from app.services.llm import FakeLLMClient
from tests.factories import DRAFT_PAYLOAD, create_draft


def test_create_draft_returns_intake_status(client: TestClient) -> None:
    body = create_draft(client)

    assert body["id"]
    assert body["status"] == "intake"
    assert body["must_haves"] == ["Python", "PostgreSQL", "REST APIs"]


def test_create_draft_rejects_short_title(client: TestClient) -> None:
    response = client.post("/api/drafts", json={**DRAFT_PAYLOAD, "title": "QA"})

    assert response.status_code == 422


def test_list_and_get_draft(client: TestClient) -> None:
    created = create_draft(client)

    listed = client.get("/api/drafts").json()
    fetched = client.get(f"/api/drafts/{created['id']}")

    assert [d["id"] for d in listed] == [created["id"]]
    assert fetched.status_code == 200
    assert fetched.json()["title"] == created["title"]


def test_get_missing_draft_returns_404(client: TestClient) -> None:
    assert client.get("/api/drafts/does-not-exist").status_code == 404


def test_patch_updates_intake_fields(client: TestClient) -> None:
    created = create_draft(client)

    response = client.patch(f"/api/drafts/{created['id']}", json={"location": "Berlin"})

    assert response.status_code == 200
    assert response.json()["location"] == "Berlin"


def test_generate_draft_creates_version_and_moves_status(client: TestClient) -> None:
    created = create_draft(client)

    response = client.post(f"/api/drafts/{created['id']}/draft")

    assert response.status_code == 201, response.text
    version = response.json()
    assert version["kind"] == "draft"
    assert version["model"] == "fake"
    assert version["content"]["summary"].startswith("Fake summary")
    assert client.get(f"/api/drafts/{created['id']}").json()["status"] == "drafted"


def test_generate_draft_twice_keeps_both_versions(client: TestClient) -> None:
    created = create_draft(client)

    client.post(f"/api/drafts/{created['id']}/draft")
    second = client.post(f"/api/drafts/{created['id']}/draft")

    assert second.status_code == 201
    versions = client.get(f"/api/drafts/{created['id']}/versions").json()
    assert len(versions) == 2
    assert versions[0]["created_at"] >= versions[1]["created_at"]


def test_generate_draft_returns_502_on_bad_model_output(client_factory) -> None:
    with client_factory(FakeLLMClient(draft={"summary": "nope"})) as test_client:
        created = create_draft(test_client)
        response = test_client.post(f"/api/drafts/{created['id']}/draft")

    assert response.status_code == 502
    assert "schema validation" in response.json()["detail"]


def test_level_draft_creates_leveled_version(client: TestClient) -> None:
    created = create_draft(client)
    client.post(f"/api/drafts/{created['id']}/draft")

    response = client.post(f"/api/drafts/{created['id']}/level", json={})

    assert response.status_code == 201, response.text
    assert response.json()["kind"] == "leveled"
    assert response.json()["content"]["level"] == "L3"
    assert client.get(f"/api/drafts/{created['id']}").json()["status"] == "leveled"


def test_level_without_draft_returns_409(client: TestClient) -> None:
    created = create_draft(client)

    response = client.post(f"/api/drafts/{created['id']}/level", json={})

    assert response.status_code == 409


def test_level_rejects_unknown_family(client: TestClient) -> None:
    created = create_draft(client)
    client.post(f"/api/drafts/{created['id']}/draft")

    response = client.post(f"/api/drafts/{created['id']}/level", json={"role_family": "marketing"})

    assert response.status_code == 422


def test_levels_endpoint_lists_families(client: TestClient) -> None:
    body = client.get("/api/levels").json()

    assert [family["key"] for family in body["families"]] == [
        "engineering",
        "product",
        "design",
        "data",
    ]
