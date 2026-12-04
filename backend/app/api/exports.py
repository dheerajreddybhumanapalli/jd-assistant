import json
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlmodel import Session

from app.api.drafts import get_draft_or_404, get_latest_version
from app.db import get_session
from app.services.export import export_filename, job_payload, render_markdown

router = APIRouter(prefix="/api/drafts", tags=["exports"])


@router.get("/{draft_id}/export", response_class=Response)
def export_draft(
    draft_id: str,
    format: Literal["json", "markdown"] = Query(default="markdown"),
    session: Session = Depends(get_session),
) -> Response:
    draft = get_draft_or_404(session, draft_id)
    version = get_latest_version(session, draft.id)
    if version is None:
        raise HTTPException(status_code=409, detail="nothing to export yet")

    if format == "json":
        body = json.dumps(job_payload(draft, version, version.content), indent=2)
        media_type = "application/json"
        extension = "json"
    else:
        body = render_markdown(draft, version.content)
        media_type = "text/markdown; charset=utf-8"
        extension = "md"

    return Response(
        content=body,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{export_filename(draft, extension)}"'
        },
    )
