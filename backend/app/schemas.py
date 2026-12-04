from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models import DraftStatus, PostingStatus, VersionKind

EmploymentType = Literal["full_time", "part_time", "contract", "internship"]


class DraftCreate(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    role_family: str = Field(min_length=2, max_length=40)
    location: str = Field(min_length=2, max_length=120)
    employment_type: EmploymentType = "full_time"
    seniority_hint: str | None = Field(default=None, max_length=80)
    team_context: str = Field(default="", max_length=2000)
    must_haves: list[str] = Field(default_factory=list, max_length=15)
    nice_to_haves: list[str] = Field(default_factory=list, max_length=15)
    responsibilities_raw: str = Field(default="", max_length=8000)


class DraftUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=120)
    role_family: str | None = Field(default=None, min_length=2, max_length=40)
    location: str | None = Field(default=None, min_length=2, max_length=120)
    employment_type: EmploymentType | None = None
    seniority_hint: str | None = Field(default=None, max_length=80)
    team_context: str | None = Field(default=None, max_length=2000)
    must_haves: list[str] | None = Field(default=None, max_length=15)
    nice_to_haves: list[str] | None = Field(default=None, max_length=15)
    responsibilities_raw: str | None = Field(default=None, max_length=8000)


class DraftContent(BaseModel):
    summary: str = Field(min_length=40, max_length=2000)
    responsibilities: list[str] = Field(min_length=3, max_length=12)
    requirements: list[str] = Field(min_length=3, max_length=12)
    nice_to_haves: list[str] = Field(default_factory=list, max_length=12)


class LeveledContent(DraftContent):
    level: str = Field(min_length=1, max_length=10)
    level_rationale: str = Field(min_length=40, max_length=2000)
    gaps: list[str] = Field(default_factory=list, max_length=12)
    changes: list[str] = Field(default_factory=list, max_length=12)


class LevelRequest(BaseModel):
    role_family: str | None = None
    target_level: str | None = None


class DraftRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    role_family: str
    location: str
    employment_type: str
    seniority_hint: str | None
    team_context: str
    must_haves: list[str]
    nice_to_haves: list[str]
    responsibilities_raw: str
    status: DraftStatus
    created_at: datetime
    updated_at: datetime


class VersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    draft_id: str
    kind: VersionKind
    content: dict[str, Any]
    model: str | None
    prompt_version: str
    created_at: datetime


class PostingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    draft_id: str
    version_id: str
    provider: str
    external_id: str | None
    status: PostingStatus
    error: str | None
    created_at: datetime
