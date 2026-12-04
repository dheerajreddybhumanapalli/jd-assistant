from dataclasses import dataclass
from typing import Any, Protocol


class AtsError(RuntimeError):
    """Base class for ATS failures surfaced as HTTP 502."""


class AtsNotConfigured(AtsError):
    """Credentials or endpoints are missing."""


class AtsAuthError(AtsError):
    """The ATS rejected our credentials."""


class AtsRequestError(AtsError):
    """The ATS accepted credentials but rejected or failed the request."""


@dataclass(frozen=True)
class AtsPostResult:
    external_id: str


class AtsAdapter(Protocol):
    name: str

    def post_job(self, payload: dict[str, Any]) -> AtsPostResult: ...
