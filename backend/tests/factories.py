from fastapi.testclient import TestClient

DRAFT_PAYLOAD = {
    "title": "Senior Backend Engineer",
    "role_family": "engineering",
    "location": "Remote (US)",
    "employment_type": "full_time",
    "seniority_hint": "senior",
    "team_context": "Billing platform team of five engineers.",
    "must_haves": ["Python", "PostgreSQL", "REST APIs"],
    "nice_to_haves": ["Kubernetes"],
    "responsibilities_raw": "Own the billing service. Mentor two engineers.",
}


def create_draft(client: TestClient, **overrides) -> dict:
    payload = {**DRAFT_PAYLOAD, **overrides}
    response = client.post("/api/drafts", json=payload)
    assert response.status_code == 201, response.text
    return response.json()
