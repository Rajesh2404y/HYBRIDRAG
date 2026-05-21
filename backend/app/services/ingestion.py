import shutil
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.entities import Chunk, Document, DocumentStatus
from app.rag.chunking import chunk_pages
from app.rag.embeddings import EmbeddingService
from app.rag.pdf import extract_pdf_pages
from app.rag.vector_store import VectorStore


class IngestionService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.embeddings = EmbeddingService()
        self.vector_store = VectorStore()

    async def save_upload(self, session: AsyncSession, owner_id: str, collection_id: str, file: UploadFile) -> Document:
        if file.content_type not in {"application/pdf", "application/octet-stream"} or not (file.filename or "").lower().endswith(".pdf"):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only PDF files are supported")
        # Sanitize filename: strip directory components and non-safe chars
        safe_name = Path(file.filename or "upload.pdf").name
        safe_name = "".join(c for c in safe_name if c.isalnum() or c in "._- ").strip() or "upload.pdf"
        if not safe_name.lower().endswith(".pdf"):
            safe_name += ".pdf"
        target = self.settings.upload_dir / owner_id / collection_id
        target.mkdir(parents=True, exist_ok=True)
        # Resolve and verify path stays within upload_dir
        storage_path = (target / f"{uuid.uuid4()}-{safe_name}").resolve()
        if not str(storage_path).startswith(str(self.settings.upload_dir.resolve())):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid file path")
        size = 0
        with storage_path.open("wb") as out:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > self.settings.max_upload_bytes:
                    raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="PDF exceeds upload size limit")
                out.write(chunk)
        document = Document(owner_id=owner_id, collection_id=collection_id, filename=safe_name, storage_path=str(storage_path), size_bytes=size)
        session.add(document)
        await session.commit()
        await session.refresh(document)
        return document

    async def ingest_document(self, session: AsyncSession, document: Document) -> None:
        document.status = DocumentStatus.processing
        await session.commit()
        try:
            pages, metadata = extract_pdf_pages(Path(document.storage_path))
            chunks = chunk_pages(pages)
            embeddings = await self.embeddings.embed_texts([chunk.content for chunk in chunks]) if chunks else []
            ids: list[str] = []
            docs: list[str] = []
            metas: list[dict] = []
            for chunk, embedding in zip(chunks, embeddings):
                embedding_id = f"chunk-{uuid.uuid4()}"
                ids.append(embedding_id)
                docs.append(chunk.content)
                meta = {
                    "owner_id": document.owner_id,
                    "collection_id": document.collection_id,
                    "document_id": document.id,
                    "filename": document.filename,
                    "page_number": chunk.page_number,
                    "chunk_index": chunk.chunk_index,
                }
                metas.append(meta)
                session.add(
                    Chunk(
                        document_id=document.id,
                        collection_id=document.collection_id,
                        owner_id=document.owner_id,
                        page_number=chunk.page_number,
                        chunk_index=chunk.chunk_index,
                        content=chunk.content,
                        token_estimate=chunk.metadata["token_estimate"],
                        embedding_id=embedding_id,
                        chunk_metadata=chunk.metadata,
                    )
                )
            if ids:
                self.vector_store.upsert(ids=ids, embeddings=embeddings, documents=docs, metadatas=metas)
            document.page_count = int(metadata.get("page_count", 0))
            document.doc_metadata = metadata
            document.status = DocumentStatus.ready
            await session.commit()
        except Exception as exc:
            document.status = DocumentStatus.failed
            document.error = str(exc)
            await session.commit()
            raise

