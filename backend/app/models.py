from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_id() -> str:
    return uuid4().hex


class DraftStatus(str, Enum):
    INTAKE = "intake"
    DRAFTED = "drafted"
    LEVELED = "leveled"
    POSTED = "posted"


class VersionKind(str, Enum):
    DRAFT = "draft"
    LEVELED = "leveled"


class PostingStatus(str, Enum):
    PENDING = "pending"
    POSTED = "posted"
    FAILED = "failed"


class JobDraft(SQLModel, table=True):
    __tablename__ = "job_drafts"

    id: str = Field(default_factory=new_id, primary_key=True)
    title: str
    role_family: str
    location: str
    employment_type: str = "full_time"
    seniority_hint: str | None = None
    team_context: str = ""
    must_haves: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    nice_to_haves: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    responsibilities_raw: str = ""
    status: DraftStatus = DraftStatus.INTAKE
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class DraftVersion(SQLModel, table=True):
    __tablename__ = "draft_versions"

    id: str = Field(default_factory=new_id, primary_key=True)
    draft_id: str = Field(foreign_key="job_drafts.id", index=True)
    kind: VersionKind
    content: dict[str, Any] = Field(sa_column=Column(JSON))
    model: str | None = None
    prompt_version: str = "v1"
    created_at: datetime = Field(default_factory=utcnow)


class Posting(SQLModel, table=True):
    __tablename__ = "postings"

    id: str = Field(default_factory=new_id, primary_key=True)
    draft_id: str = Field(foreign_key="job_drafts.id", index=True)
    version_id: str = Field(foreign_key="draft_versions.id")
    provider: str
    external_id: str | None = None
    payload: dict[str, Any] = Field(sa_column=Column(JSON))
    status: PostingStatus = PostingStatus.PENDING
    error: str | None = None
    created_at: datetime = Field(default_factory=utcnow)
