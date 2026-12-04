from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.api.deps import get_llm
from app.db import get_session
from app.models import DraftStatus, DraftVersion, JobDraft, VersionKind, utcnow
from app.schemas import DraftContent, DraftCreate, DraftRead, DraftUpdate, LevelRequest, VersionRead
from app.services.drafting import PROMPT_VERSION, generate_draft
from app.services.leveling import (
    PROMPT_VERSION as LEVEL_PROMPT_VERSION,
)
from app.services.leveling import (
    generate_leveled,
    get_family,
)
from app.services.llm import LLMClient

router = APIRouter(prefix="/api/drafts", tags=["drafts"])


def get_draft_or_404(session: Session, draft_id: str) -> JobDraft:
    draft = session.get(JobDraft, draft_id)
    if draft is None:
        raise HTTPException(status_code=404, detail=f"draft {draft_id} not found")
    return draft


@router.post("", response_model=DraftRead, status_code=status.HTTP_201_CREATED)
def create_draft(payload: DraftCreate, session: Session = Depends(get_session)) -> JobDraft:
    draft = JobDraft(**payload.model_dump())
    session.add(draft)
    session.commit()
    session.refresh(draft)
    return draft


@router.get("", response_model=list[DraftRead])
def list_drafts(session: Session = Depends(get_session)) -> list[JobDraft]:
    return list(session.exec(select(JobDraft).order_by(JobDraft.created_at.desc())).all())


@router.get("/{draft_id}", response_model=DraftRead)
def read_draft(draft_id: str, session: Session = Depends(get_session)) -> JobDraft:
    return get_draft_or_404(session, draft_id)


@router.patch("/{draft_id}", response_model=DraftRead)
def update_draft(
    draft_id: str,
    payload: DraftUpdate,
    session: Session = Depends(get_session),
) -> JobDraft:
    draft = get_draft_or_404(session, draft_id)
    if draft.status != DraftStatus.INTAKE:
        raise HTTPException(
            status_code=409,
            detail="intake fields are locked once a draft has been generated",
        )
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(draft, field, value)
    draft.updated_at = utcnow()
    session.add(draft)
    session.commit()
    session.refresh(draft)
    return draft


def get_latest_version(session: Session, draft_id: str) -> DraftVersion | None:
    statement = (
        select(DraftVersion)
        .where(DraftVersion.draft_id == draft_id)
        .order_by(DraftVersion.created_at.desc())
    )
    return session.exec(statement).first()


def save_version(
    session: Session,
    draft: JobDraft,
    kind: VersionKind,
    content: dict,
    model: str,
    prompt_version: str,
) -> DraftVersion:
    version = DraftVersion(
        draft_id=draft.id,
        kind=kind,
        content=content,
        model=model,
        prompt_version=prompt_version,
    )
    session.add(version)
    draft.updated_at = utcnow()
    session.add(draft)
    session.commit()
    session.refresh(version)
    return version


@router.post("/{draft_id}/draft", response_model=VersionRead, status_code=201)
def generate_draft_version(
    draft_id: str,
    session: Session = Depends(get_session),
    llm: LLMClient = Depends(get_llm),
) -> DraftVersion:
    draft = get_draft_or_404(session, draft_id)
    if draft.status == DraftStatus.POSTED:
        raise HTTPException(status_code=409, detail="cannot regenerate a posted draft")
    content = generate_draft(draft, llm)
    version = save_version(
        session, draft, VersionKind.DRAFT, content.model_dump(), llm.model, PROMPT_VERSION
    )
    draft.status = DraftStatus.DRAFTED
    session.add(draft)
    session.commit()
    session.refresh(version)
    return version


@router.get("/{draft_id}/versions", response_model=list[VersionRead])
def list_versions(draft_id: str, session: Session = Depends(get_session)) -> list[DraftVersion]:
    get_draft_or_404(session, draft_id)
    statement = (
        select(DraftVersion)
        .where(DraftVersion.draft_id == draft_id)
        .order_by(DraftVersion.created_at.desc())
    )
    return list(session.exec(statement).all())


@router.post("/{draft_id}/level", response_model=VersionRead, status_code=201)
def level_draft(
    draft_id: str,
    payload: LevelRequest,
    session: Session = Depends(get_session),
    llm: LLMClient = Depends(get_llm),
) -> DraftVersion:
    draft = get_draft_or_404(session, draft_id)
    if draft.status not in (DraftStatus.DRAFTED, DraftStatus.LEVELED):
        raise HTTPException(status_code=409, detail="generate a draft before leveling it")

    base_version = get_latest_version(session, draft.id)
    if base_version is None:
        raise HTTPException(status_code=409, detail="generate a draft before leveling it")

    base = DraftContent.model_validate(base_version.content)
    try:
        family = get_family(payload.role_family or draft.role_family)
    except KeyError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if payload.target_level:
        try:
            family.level(payload.target_level)
        except KeyError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    content = generate_leveled(draft, base, family, payload.target_level, llm)
    version = save_version(
        session,
        draft,
        VersionKind.LEVELED,
        content.model_dump(),
        llm.model,
        LEVEL_PROMPT_VERSION,
    )
    draft.status = DraftStatus.LEVELED
    session.add(draft)
    session.commit()
    session.refresh(version)
    return version
