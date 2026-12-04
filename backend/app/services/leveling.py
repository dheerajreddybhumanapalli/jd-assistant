import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from pydantic import ValidationError

from app.models import JobDraft
from app.schemas import DraftContent, LeveledContent
from app.services.drafting import load_prompt
from app.services.llm import LLMClient, LLMOutputError

PROMPT_VERSION = "level.v1"
DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "levels.json"
SYSTEM_PROMPT = load_prompt("level_jd.md")


@dataclass(frozen=True)
class Level:
    key: str
    label: str
    scope: str
    expectations: tuple[str, ...]


@dataclass(frozen=True)
class RoleFamily:
    key: str
    label: str
    levels: tuple[Level, ...]

    def level(self, key: str) -> Level:
        for level in self.levels:
            if level.key == key:
                return level
        raise KeyError(f"unknown level '{key}' for family '{self.key}'")


@lru_cache
def load_families() -> dict[str, RoleFamily]:
    raw = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    families: dict[str, RoleFamily] = {}
    for family in raw["families"]:
        levels = tuple(
            Level(
                key=level["key"],
                label=level["label"],
                scope=level["scope"],
                expectations=tuple(level["expectations"]),
            )
            for level in family["levels"]
        )
        families[family["key"]] = RoleFamily(
            key=family["key"], label=family["label"], levels=levels
        )
    return families


def get_family(key: str) -> RoleFamily:
    families = load_families()
    if key not in families:
        raise KeyError(f"unknown role family '{key}'; valid families: {sorted(families)}")
    return families[key]


def rubric_block(family: RoleFamily) -> str:
    lines = [f"Role family: {family.label}"]
    for level in family.levels:
        lines.append(f"- {level.key} {level.label}")
        lines.append(f"  scope: {level.scope}")
        lines.extend(f"  expectation: {expectation}" for expectation in level.expectations)
    return "\n".join(lines)


def build_system_prompt(family: RoleFamily, target_level: str | None) -> str:
    target = (
        f"Target level requested by the hiring manager: {target_level}."
        if target_level
        else "No target level supplied; recommend the best-fitting level."
    )
    return f"{SYSTEM_PROMPT}\n\n## Rubric\n{rubric_block(family)}\n\n{target}"


def build_user_prompt(draft: JobDraft, base: DraftContent) -> str:
    return "\n".join(
        [
            f"Title: {draft.title}",
            f"Seniority hint: {draft.seniority_hint or 'none'}",
            f"Team context: {draft.team_context or 'none'}",
            "Current draft (JSON):",
            base.model_dump_json(indent=2),
        ]
    )


def generate_leveled(
    draft: JobDraft,
    base: DraftContent,
    family: RoleFamily,
    target_level: str | None,
    llm: LLMClient,
) -> LeveledContent:
    raw = llm.complete_json(
        system=build_system_prompt(family, target_level),
        user=build_user_prompt(draft, base),
    )
    try:
        content = LeveledContent.model_validate(raw)
    except ValidationError as exc:
        raise LLMOutputError(f"leveling output failed schema validation: {exc}") from exc

    if target_level and content.level != target_level:
        changes = [
            *content.changes,
            f"Level pinned to requested target {target_level} (model suggested {content.level}).",
        ]
        content = content.model_copy(update={"level": target_level, "changes": changes})

    try:
        family.level(content.level)
    except KeyError as exc:
        raise LLMOutputError(
            f"model returned level '{content.level}', which is not in the {family.key} rubric"
        ) from exc
    return content
