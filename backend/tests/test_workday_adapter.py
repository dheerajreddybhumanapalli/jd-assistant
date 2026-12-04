import httpx
import pytest

from app.services.ats.base import AtsAuthError, AtsNotConfigured, AtsRequestError
from app.services.ats.workday import WorkdayAdapter, build_job_posting_xml

BASE = "https://wd2-impl-services1.workday.com"
POSTING = f"{BASE}/ccx/service/acme/Recruiting/v42.0/Job_Posting"
PAYLOAD = {
    "title": "Senior Backend Engineer",
    "location": "Remote (US)",
    "summary": "Own billing for a small team.",
    "responsibilities": ["Own R&D billing reliability."],
    "requirements": ["Five years of Python."],
    "nice_to_haves": [],
}


def make_adapter(handler: httpx.MockTransport) -> WorkdayAdapter:
    return WorkdayAdapter(
        base_url=BASE,
        tenant="acme",
        client_id="client-id",
        client_secret="client-secret",
        job_posting_url=POSTING,
        http_client=httpx.Client(transport=handler),
    )


def test_posts_token_then_xml_and_returns_external_id() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.path.endswith("/token"):
            return httpx.Response(200, json={"access_token": "token-123"})
        return httpx.Response(200, json={"job_posting_id": "WD-42"})

    result = make_adapter(httpx.MockTransport(handler)).post_job(PAYLOAD)

    assert result.external_id == "WD-42"
    assert seen[0].url.path == "/ccx/oauth2/acme/token"
    assert seen[1].headers["authorization"] == "Bearer token-123"
    assert b"R&amp;D" in seen[1].content


def test_token_is_cached_across_posts() -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.url.path.endswith("/token"):
            return httpx.Response(200, json={"access_token": "token-123"})
        return httpx.Response(200, json={"job_posting_id": "WD-42"})

    adapter = make_adapter(httpx.MockTransport(handler))
    adapter.post_job(PAYLOAD)
    adapter.post_job(PAYLOAD)

    assert calls.count("/ccx/oauth2/acme/token") == 1


def test_rejected_credentials_raise_auth_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "invalid_client"})

    with pytest.raises(AtsAuthError):
        make_adapter(httpx.MockTransport(handler)).post_job(PAYLOAD)


def test_rejected_posting_raises_request_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/token"):
            return httpx.Response(200, json={"access_token": "token-123"})
        return httpx.Response(400, text="bad payload")

    with pytest.raises(AtsRequestError):
        make_adapter(httpx.MockTransport(handler)).post_job(PAYLOAD)


def test_unconfigured_adapter_raises_not_configured() -> None:
    adapter = WorkdayAdapter(
        base_url="",
        tenant="",
        client_id="",
        client_secret="",
        job_posting_url="",
    )

    with pytest.raises(AtsNotConfigured):
        adapter.post_job(PAYLOAD)


def test_xml_escapes_user_content() -> None:
    xml = build_job_posting_xml({**PAYLOAD, "title": "R&D <Engineer>"})

    assert "R&amp;D &lt;Engineer&gt;" in xml
    assert xml.startswith('<?xml version="1.0" encoding="UTF-8"?>')
