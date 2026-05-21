import asyncio
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.api import auth, chat, collections, documents, health, search
from app.core.config import get_settings
from app.db.base import Base
from app.db.session import _engine, AsyncSessionLocal

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("raghybrid")


async def create_tables() -> None:
    async with _engine().begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def _reingest_queued() -> None:
    from app.models.entities import Document, DocumentStatus
    from app.services.ingestion import IngestionService
    async with AsyncSessionLocal() as session:
        queued = (await session.scalars(
            select(Document).where(Document.status == DocumentStatus.queued)
        )).all()
        for doc in queued:
            logger.info("Re-ingesting queued document: %s", doc.filename)
            asyncio.create_task(_ingest(doc.id))


async def _ingest(document_id: str) -> None:
    from app.models.entities import Document
    from app.services.ingestion import IngestionService
    async with AsyncSessionLocal() as session:
        doc = await session.get(Document, document_id)
        if doc:
            await IngestionService().ingest_document(session, doc)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, version="1.0.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            settings.frontend_origin,
            "http://localhost:3000",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:5174",
            "http://127.0.0.1:5174",
            "http://127.0.0.1:8001",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router, prefix="/api")
    app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
    app.include_router(collections.router, prefix="/api/collections", tags=["collections"])
    app.include_router(documents.router, prefix="/api/documents", tags=["documents"])
    app.include_router(search.router, prefix="/api/search", tags=["search"])
    app.include_router(chat.router, prefix="/api/chat", tags=["chat"])

    @app.on_event("startup")
    async def startup() -> None:
        await create_tables()
        await _reingest_queued()
        logger.info("Hybrid RAG platform started")

    return app


app = create_app()

