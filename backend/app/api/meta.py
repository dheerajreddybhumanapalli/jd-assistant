from fastapi import APIRouter

from app.config import get_settings
from app.services.leveling import load_families

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/meta")
def meta() -> dict[str, str]:
    settings = get_settings()
    return {"llm_provider": settings.llm_provider, "ats_provider": settings.ats_provider}


@router.get("/levels")
def levels() -> dict:
    return {
        "families": [
            {
                "key": family.key,
                "label": family.label,
                "levels": [{"key": level.key, "label": level.label} for level in family.levels],
            }
            for family in load_families().values()
        ]
    }
