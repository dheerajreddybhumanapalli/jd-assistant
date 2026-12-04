from fastapi.testclient import TestClient

from app.models import DraftVersion, JobDraft, VersionKind
from app.services.export import export_filename, job_payload, render_markdown, slugify
from tests.factories import DRAFT_PAYLOAD, create_draft


def make_draft() -> JobDraft:
    return JobDraft(**DRAFT_PAYLOAD)


def make_version(content: dict) -> DraftVersion:
    return DraftVersion(draft_id="d1", kind=VersionKind.LEVELED, content=content)


CONTENT = {
    "summary": "You will own the billing platform for a five-person team.",
    "responsibilities": ["Own billing reliability and on-call."],
    "requirements": ["Five years of Python."],
    "nice_to_haves": ["Kubernetes"],
    "level": "L3",
    "level_rationale": "Scope matches the L3 band.",
    "gaps": [],
    "changes": [],
}


def test_slugify() -> None:
    assert slugify("Senior Backend Engineer / Remote (US)") == "senior-backend-engineer-remote-us"
    assert slugify("***") == "job-description"


def test_export_filename_uses_slug_and_extension() -> None:
    assert export_filename(make_draft(), "md") == "senior-backend-engineer.md"


def test_render_markdown_contains_all_sections() -> None:
    markdown = render_markdown(make_draft(), CONTENT)

    assert markdown.startswith("# Senior Backend Engineer")
    assert "**Level:** L3" in markdown
    assert "## Responsibilities" in markdown
    assert "- Own billing reliability and on-call." in markdown
    assert "## Nice to have" in markdown


def test_job_payload_is_stable_for_ats() -> None:
    payload = job_payload(make_draft(), make_version(CONTENT), CONTENT)

    assert payload["title"] == "Senior Backend Engineer"
    assert payload["level"] == "L3"
    assert payload["requirements"] == ["Five years of Python."]
    assert payload["source"] == "jd-assistant"


def test_export_markdown_downloads_file(client: TestClient) -> None:
    created = create_draft(client)
    client.post(f"/api/drafts/{created['id']}/draft")

    response = client.get(f"/api/drafts/{created['id']}/export?format=markdown")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/markdown")
    assert 'filename="senior-backend-engineer.md"' in response.headers["content-disposition"]
    assert response.text.startswith("# Senior Backend Engineer")


def test_export_json_returns_payload(client: TestClient) -> None:
    created = create_draft(client)
    client.post(f"/api/drafts/{created['id']}/draft")

    response = client.get(f"/api/drafts/{created['id']}/export?format=json")

    assert response.status_code == 200
    assert response.json()["title"] == "Senior Backend Engineer"


def test_export_without_version_returns_409(client: TestClient) -> None:
    created = create_draft(client)

    assert client.get(f"/api/drafts/{created['id']}/export").status_code == 409
