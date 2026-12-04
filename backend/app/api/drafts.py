from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.db import get_session
from app.models import DraftStatus, JobDraft, utcnow
from app.schemas import DraftCreate, DraftRead, DraftUpdate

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
