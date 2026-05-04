from fastapi import APIRouter

from ..ai.client import get_ai_client
from ..config import get_settings
from ..sources import get_registry

router = APIRouter()


@router.get("/health")
def health() -> dict:
    s = get_settings()
    ai = get_ai_client()
    registry = get_registry()
    return {
        "status": "ok",
        "env": s.env,
        "ai_configured": ai.has_key,
        "model_synthesis": s.model_synthesis,
        "sources": [{"name": s.name, "enabled": s.enabled} for s in registry.sources],
    }
