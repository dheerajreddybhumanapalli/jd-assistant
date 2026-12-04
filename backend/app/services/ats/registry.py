from app.config import Settings
from app.services.ats.base import AtsAdapter
from app.services.ats.mock import MockAtsAdapter
from app.services.ats.workday import WorkdayAdapter


def build_ats_adapter(settings: Settings) -> AtsAdapter:
    if settings.ats_provider == "mock":
        return MockAtsAdapter()
    if settings.ats_provider == "workday":
        return WorkdayAdapter(
            base_url=settings.workday_base_url,
            tenant=settings.workday_tenant,
            client_id=settings.workday_client_id,
            client_secret=settings.workday_client_secret,
            job_posting_url=settings.workday_job_posting_url,
        )
    raise ValueError(f"unknown ATS_PROVIDER: {settings.ats_provider}")
