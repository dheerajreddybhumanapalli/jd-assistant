import json
import re
from typing import Any
from xml.sax.saxutils import escape

import httpx

from app.services.ats.base import (
    AtsAuthError,
    AtsNotConfigured,
    AtsPostResult,
    AtsRequestError,
)


def build_job_posting_xml(payload: dict[str, Any]) -> str:
    responsibilities = "".join(
        f"<li>{escape(str(item))}</li>" for item in payload["responsibilities"]
    )
    requirements = "".join(f"<li>{escape(str(item))}</li>" for item in payload["requirements"])
    nice_to_haves = "".join(
        f"<li>{escape(str(item))}</li>" for item in payload.get("nice_to_haves", [])
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Job_Posting xmlns="urn:com.workday/bsvc">'
        f"<Job_Title>{escape(str(payload['title']))}</Job_Title>"
        f"<Location>{escape(str(payload['location']))}</Location>"
        f"<Job_Description><Summary>{escape(str(payload['summary']))}</Summary>"
        f"<Responsibilities><ul>{responsibilities}</ul></Responsibilities>"
        f"<Requirements><ul>{requirements}</ul></Requirements>"
        f"<Nice_To_Haves><ul>{nice_to_haves}</ul></Nice_To_Haves>"
        "</Job_Description>"
        "</Job_Posting>"
    )


def extract_external_id(response: httpx.Response) -> str:
    text = response.text
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        data = None
    if isinstance(data, dict):
        for key in ("job_posting_id", "id", "Job_Requisition_ID"):
            if data.get(key):
                return str(data[key])
    match = re.search(r"<Job_(?:Posting|Requisition)_ID>([^<]+)<", text)
    if match:
        return match.group(1)
    raise AtsRequestError("workday response contained no job posting id")


class WorkdayAdapter:
    """Workday Recruiting adapter.

    Live use requires a Workday tenant, an Integration System User and the tenant's
    Recruiting web-service URL. See docs/workday-integration.md.
    """

    name = "workday"

    def __init__(
        self,
        *,
        base_url: str,
        tenant: str,
        client_id: str,
        client_secret: str,
        job_posting_url: str,
        timeout: float = 30.0,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._tenant = tenant
        self._client_id = client_id
        self._client_secret = client_secret
        self._job_posting_url = job_posting_url
        self._http = http_client or httpx.Client(timeout=timeout)
        self._token_value: str | None = None

    def is_configured(self) -> bool:
        return all(
            [
                self._base_url,
                self._tenant,
                self._client_id,
                self._client_secret,
                self._job_posting_url,
            ]
        )

    def _token(self) -> str:
        if self._token_value:
            return self._token_value
        if not self.is_configured():
            raise AtsNotConfigured("Workday is not configured: set the WORKDAY_* env vars")

        response = self._http.post(
            f"{self._base_url}/ccx/oauth2/{self._tenant}/token",
            data={"grant_type": "client_credentials", "scope": "System"},
            auth=(self._client_id, self._client_secret),
        )
        if response.status_code == 401:
            raise AtsAuthError("Workday rejected the client credentials")
        if response.status_code >= 400:
            raise AtsRequestError(
                f"Workday token endpoint returned {response.status_code}: {response.text[:300]}"
            )

        token = response.json().get("access_token")
        if not token:
            raise AtsAuthError("Workday token response contained no access_token")
        self._token_value = token
        return token

    def post_job(self, payload: dict[str, Any]) -> AtsPostResult:
        if not self.is_configured():
            raise AtsNotConfigured("Workday is not configured: set the WORKDAY_* env vars")

        response = self._http.post(
            self._job_posting_url,
            content=build_job_posting_xml(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self._token()}",
                "Content-Type": "application/xml",
            },
        )
        if response.status_code == 401:
            raise AtsAuthError("Workday rejected the access token")
        if response.status_code >= 400:
            raise AtsRequestError(f"Workday returned {response.status_code}: {response.text[:300]}")
        return AtsPostResult(external_id=extract_external_id(response))
