from app.services.ats.base import AtsPostResult
from app.services.ats.mock import MockAtsAdapter


def test_mock_adapter_returns_external_id_and_records_payload() -> None:
    adapter = MockAtsAdapter()
    payload = {"title": "Senior Backend Engineer"}

    result = adapter.post_job(payload)

    assert isinstance(result, AtsPostResult)
    assert result.external_id.startswith("MOCK-")
    assert adapter.posted == [payload]
