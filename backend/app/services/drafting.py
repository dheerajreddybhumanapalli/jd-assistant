from pathlib import Path

from pydantic import ValidationError

from app.models import JobDraft
from app.schemas import DraftContent
from app.services.llm import LLMClient, LLMOutputError

PROMPT_VERSION = "draft.v1"
PROMPT_DIR = Path(__file__).resolve().parent.parent / "prompts"


def load_prompt(name: str) -> str:
    return (PROMPT_DIR / name).read_text(encoding="utf-8")


SYSTEM_PROMPT = load_prompt("draft_jd.md")


def build_user_prompt(draft: JobDraft) -> str:
    lines = [
        f"Title: {draft.title}",
        f"Role family: {draft.role_family}",
        f"Location: {draft.location}",
        f"Employment type: {draft.employment_type}",
        f"Seniority hint: {draft.seniority_hint or 'not specified'}",
        f"Team context: {draft.team_context or 'not specified'}",
        "Must-haves:",
        *(f"- {item}" for item in draft.must_haves),
        "Nice-to-haves:",
        *(f"- {item}" for item in draft.nice_to_haves),
        "Raw responsibilities:",
        draft.responsibilities_raw or "none provided",
    ]
    return "\n".join(lines)


def generate_draft(draft: JobDraft, llm: LLMClient) -> DraftContent:
    raw = llm.complete_json(system=SYSTEM_PROMPT, user=build_user_prompt(draft))
    try:
        return DraftContent.model_validate(raw)
    except ValidationError as exc:
        raise LLMOutputError(f"draft output failed schema validation: {exc}") from exc
