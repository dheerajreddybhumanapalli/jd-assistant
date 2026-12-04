from app.config import get_settings
from app.services.llm import LLMClient, build_llm


def get_llm() -> LLMClient:
    return build_llm(get_settings())
