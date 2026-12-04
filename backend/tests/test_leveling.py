import pytest

from app.models import JobDraft
from app.schemas import DraftContent
from app.services.leveling import generate_leveled, get_family
from app.services.llm import FAKE_DRAFT, FakeLLMClient, LLMOutputError
from tests.factories import DRAFT_PAYLOAD


def make_draft(**overrides) -> JobDraft:
    return JobDraft(**{**DRAFT_PAYLOAD, **overrides})


def base_content() -> DraftContent:
    return DraftContent.model_validate(FAKE_DRAFT)


def test_generate_leveled_returns_level_from_rubric() -> None:
    content = generate_leveled(
        make_draft(), base_content(), get_family("engineering"), None, FakeLLMClient()
    )

    assert content.level == "L3"
    assert content.level_rationale.startswith("Fake rationale")


def test_target_level_is_pinned_and_logged_as_change() -> None:
    content = generate_leveled(
        make_draft(), base_content(), get_family("engineering"), "L4", FakeLLMClient()
    )

    assert content.level == "L4"
    assert any("pinned" in change.lower() for change in content.changes)


def test_level_outside_rubric_is_rejected() -> None:
    bad = FakeLLMClient(leveled={**FAKE_DRAFT, "level": "L9", "level_rationale": "x" * 40})

    with pytest.raises(LLMOutputError):
        generate_leveled(make_draft(), base_content(), get_family("engineering"), None, bad)
