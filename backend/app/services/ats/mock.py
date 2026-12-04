from typing import Any
from uuid import uuid4

from app.services.ats.base import AtsPostResult


class MockAtsAdapter:
    """In-memory adapter: always succeeds, used for demos, e2e and tests."""

    name = "mock"

    def __init__(self) -> None:
        self.posted: list[dict[str, Any]] = []

    def post_job(self, payload: dict[str, Any]) -> AtsPostResult:
        self.posted.append(payload)
        return AtsPostResult(external_id=f"MOCK-{uuid4().hex[:8].upper()}")
