from fastapi import APIRouter
from app.core.config import get_settings

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check():
    """Lightweight health check reporting service configuration status."""
    settings = get_settings()
    return {
        "status": "ok",
        "service": "REE Enterprise Knowledge AI",
        "version": settings.APP_VERSION,
        "active_inference_provider": settings.INFERENCE_PROVIDER,
        "integrations": {
            "supabase_configured": bool(settings.SUPABASE_URL and settings.SUPABASE_ANON_KEY),
            "qdrant_configured": bool(settings.QDRANT_URL and settings.QDRANT_API_KEY),
            "neo4j_configured": bool(settings.NEO4J_URI and settings.NEO4J_PASSWORD),
            "huggingface_configured": bool(settings.HUGGINGFACE_API_TOKEN),
            "analytics_db_configured": bool(settings.ANALYTICS_READONLY_DATABASE_URL),
        },
    }
