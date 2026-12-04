import re
from typing import Any

from app.models import DraftVersion, JobDraft

EMPLOYMENT_LABELS = {
    "full_time": "Full time",
    "part_time": "Part time",
    "contract": "Contract",
    "internship": "Internship",
}


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "job-description"


def export_filename(draft: JobDraft, extension: str) -> str:
    return f"{slugify(draft.title)}.{extension}"


def job_payload(draft: JobDraft, version: DraftVersion, content: dict[str, Any]) -> dict[str, Any]:
    return {
        "source": "jd-assistant",
        "draft_id": draft.id,
        "version_id": version.id,
        "title": draft.title,
        "role_family": draft.role_family,
        "location": draft.location,
        "employment_type": draft.employment_type,
        "level": content.get("level"),
        "summary": content["summary"],
        "responsibilities": list(content["responsibilities"]),
        "requirements": list(content["requirements"]),
        "nice_to_haves": list(content.get("nice_to_haves", [])),
    }


def render_markdown(draft: JobDraft, content: dict[str, Any]) -> str:
    lines = [f"# {draft.title}", ""]
    if content.get("level"):
        lines += [f"**Level:** {content['level']}", ""]
    lines += [
        f"**Location:** {draft.location}",
        f"**Employment type:** {EMPLOYMENT_LABELS.get(draft.employment_type, draft.employment_type)}",
        "",
        "## About the role",
        "",
        content["summary"],
        "",
        "## Responsibilities",
        "",
        *(f"- {item}" for item in content["responsibilities"]),
        "",
        "## Requirements",
        "",
        *(f"- {item}" for item in content["requirements"]),
        "",
    ]
    if content.get("nice_to_haves"):
        lines += ["## Nice to have", "", *(f"- {item}" for item in content["nice_to_haves"]), ""]
    return "\n".join(lines).rstrip() + "\n"
