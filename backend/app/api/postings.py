from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.api.deps import get_ats_adapter
from app.api.drafts import get_draft_or_404, get_latest_version
from app.db import get_session
from app.models import DraftStatus, JobDraft, Posting, PostingStatus
from app.schemas import PostingRead
from app.services.ats.base import AtsAdapter, AtsError
from app.services.export import job_payload

router = APIRouter(prefix="/api/drafts", tags=["postings"])


@router.post("/{draft_id}/post", response_model=PostingRead, status_code=status.HTTP_201_CREATED)
def post_draft(
    draft_id: str,
    session: Session = Depends(get_session),
    adapter: AtsAdapter = Depends(get_ats_adapter),
) -> Posting:
    draft: JobDraft = get_draft_or_404(session, draft_id)
    version = get_latest_version(session, draft.id)
    if version is None:
        raise HTTPException(status_code=409, detail="nothing to post yet")

    payload = job_payload(draft, version, version.content)
    posting = Posting(
        draft_id=draft.id,
        version_id=version.id,
        provider=adapter.name,
        payload=payload,
        status=PostingStatus.PENDING,
    )
    session.add(posting)
    session.commit()
    session.refresh(posting)

    try:
        result = adapter.post_job(payload)
    except AtsError as exc:
        posting.status = PostingStatus.FAILED
        posting.error = str(exc)
        session.add(posting)
        session.commit()
        raise HTTPException(status_code=502, detail=f"{adapter.name}: {exc}") from exc

    posting.external_id = result.external_id
    posting.status = PostingStatus.POSTED
    draft.status = DraftStatus.POSTED
    session.add(posting)
    session.add(draft)
    session.commit()
    session.refresh(posting)
    return posting


@router.get("/{draft_id}/postings", response_model=list[PostingRead])
def list_postings(draft_id: str, session: Session = Depends(get_session)) -> list[Posting]:
    get_draft_or_404(session, draft_id)
    statement = (
        select(Posting).where(Posting.draft_id == draft_id).order_by(Posting.created_at.desc())
    )
    return list(session.exec(statement).all())
