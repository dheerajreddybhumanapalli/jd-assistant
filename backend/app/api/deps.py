from app.config import get_settings
from app.services.ats.base import AtsAdapter
from app.services.ats.registry import build_ats_adapter
from app.services.llm import LLMClient, build_llm


def get_llm() -> LLMClient:
    return build_llm(get_settings())


def get_ats_adapter() -> AtsAdapter:
    return build_ats_adapter(get_settings())
