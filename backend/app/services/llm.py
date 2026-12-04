import copy
from typing import Any, Protocol


class LLMError(RuntimeError):
    """Base class for LLM failures surfaced as HTTP 502."""


class LLMOutputError(LLMError):
    """The model returned something that is not valid JSON for the requested schema."""


class LLMClient(Protocol):
    @property
    def model(self) -> str: ...

    def complete_json(self, *, system: str, user: str) -> dict[str, Any]: ...


FAKE_DRAFT: dict[str, Any] = {
    "summary": (
        "Fake summary for a role that builds reliable services with a small, focused team. "
        "You will own delivery end to end and partner with product and design."
    ),
    "responsibilities": [
        "Design and ship services that handle billing events reliably.",
        "Partner with product to scope work and sequence delivery.",
        "Mentor engineers through reviews and pairing.",
        "Improve observability and on-call ergonomics for the team.",
    ],
    "requirements": [
        "Five or more years building backend services in Python.",
        "Production experience with PostgreSQL and REST APIs.",
        "Comfort owning a service through on-call.",
    ],
    "nice_to_haves": ["Kubernetes", "Event-driven architecture"],
}

FAKE_LEVELED: dict[str, Any] = {
    **FAKE_DRAFT,
    "level": "L3",
    "level_rationale": (
        "Fake rationale: the scope spans a single service with shared ownership, which maps to "
        "the L3 band in the engineering rubric."
    ),
    "gaps": ["No explicit scope statement for cross-team impact."],
    "changes": [
        "Rewrote responsibilities to emphasise ownership of outcomes, not tasks.",
        "Added a requirement about mentoring to match the L3 band.",
    ],
}


class FakeLLMClient:
    """Deterministic client used by tests, CI and local demos (LLM_PROVIDER=fake)."""

    model = "fake"

    def __init__(
        self,
        *,
        draft: dict[str, Any] | None = None,
        leveled: dict[str, Any] | None = None,
    ) -> None:
        self._draft = draft if draft is not None else FAKE_DRAFT
        self._leveled = leveled if leveled is not None else FAKE_LEVELED
        self.calls: list[tuple[str, str]] = []

    def complete_json(self, *, system: str, user: str) -> dict[str, Any]:
        self.calls.append((system, user))
        if "LEVELING_TASK" in system:
            return copy.deepcopy(self._leveled)
        if "DRAFTING_TASK" in system:
            return copy.deepcopy(self._draft)
        raise LLMError("unrecognised prompt: missing task marker")


def build_llm(settings) -> LLMClient:
    if settings.llm_provider == "fake":
        return FakeLLMClient()
    from app.services.openai_client import OpenAIClient

    return OpenAIClient(
        api_key=settings.openai_api_key,
        model=settings.openai_model,
        base_url=settings.openai_base_url,
    )
