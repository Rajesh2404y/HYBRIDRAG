from fastapi import APIRouter

from app.core.config import get_settings

router = APIRouter()


@router.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "hybrid-rag-api"}


@router.get("/health/ai")
async def health_ai() -> dict:
    settings = get_settings()
    if settings.has_openai and settings.has_groq:
        provider = "openai+groq"
        model = f"{settings.openai_chat_model} / {settings.groq_chat_model}"
    elif settings.has_openai:
        provider = "openai"
        model = settings.openai_chat_model
    elif settings.has_groq:
        provider = "groq"
        model = settings.groq_chat_model
    else:
        provider = "local"
        model = "knowledge-engine"
    return {
        "provider": provider,
        "model": model,
        "openai": settings.has_openai,
        "groq": settings.has_groq,
    }
