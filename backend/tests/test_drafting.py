import pytest

from app.models import JobDraft
from app.schemas import DraftContent
from app.services.drafting import build_user_prompt, generate_draft
from app.services.llm import FakeLLMClient, LLMOutputError
from tests.factories import DRAFT_PAYLOAD


def make_draft(**overrides) -> JobDraft:
    return JobDraft(**{**DRAFT_PAYLOAD, **overrides})


def test_generate_draft_returns_validated_content() -> None:
    content = generate_draft(make_draft(), FakeLLMClient())

    assert isinstance(content, DraftContent)
    assert content.responsibilities[0].startswith("Design")
    assert len(content.requirements) >= 3


def test_user_prompt_includes_every_intake_field() -> None:
    prompt = build_user_prompt(make_draft())

    for expected in ["Senior Backend Engineer", "engineering", "Remote (US)", "senior", "Python"]:
        assert expected in prompt


def test_invalid_model_output_raises_llm_output_error() -> None:
    bad = FakeLLMClient(draft={"summary": "too short"})

    with pytest.raises(LLMOutputError):
        generate_draft(make_draft(), bad)
