import asyncio

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user
from app.db.session import AsyncSessionLocal, get_session
from app.models.entities import Collection, Document, User
from app.schemas.api import DocumentOut
from app.services.ingestion import IngestionService

router = APIRouter()


async def ingest_in_background(document_id: str) -> None:
    async with AsyncSessionLocal() as session:
        document = await session.get(Document, document_id)
        if document:
            await IngestionService().ingest_document(session, document)


@router.get("", response_model=list[DocumentOut])
async def list_documents(collection_id: str | None = None, user: User = Depends(current_user), session: AsyncSession = Depends(get_session)) -> list[Document]:
    stmt = select(Document).where(Document.owner_id == user.id).order_by(Document.created_at.desc())
    if collection_id:
        stmt = stmt.where(Document.collection_id == collection_id)
    return list((await session.scalars(stmt)).all())


@router.post("/upload", response_model=list[DocumentOut])
async def upload_documents(
    collection_id: str,
    files: list[UploadFile] = File(...),
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> list[Document]:
    collection = await session.scalar(select(Collection).where(Collection.id == collection_id, Collection.owner_id == user.id))
    if not collection:
        raise HTTPException(status_code=404, detail="Collection not found")
    service = IngestionService()
    documents = []
    for file in files:
        document = await service.save_upload(session, user.id, collection.id, file)
        documents.append(document)
        asyncio.create_task(ingest_in_background(document.id))
    return documents

