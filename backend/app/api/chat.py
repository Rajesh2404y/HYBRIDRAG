import json
import math

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user
from app.db.session import AsyncSessionLocal, get_session
from app.models.entities import Chat, Chunk, Message, MessageRole, User
from app.rag.query_router import classify_query
from app.rag.retriever import HybridRetriever
from app.schemas.api import ChatCreate, ChatMessageRequest, ChatOut, Citation, MessageOut, WebSource
from app.services.llm import LLMService
from app.services.realtime_agent import stream_web_answer

router = APIRouter()

# Minimum relevance score for a retrieved chunk to be used as a citation
_MIN_SCORE = 0.10


@router.get("", response_model=list[ChatOut])
async def list_chats(user: User = Depends(current_user), session: AsyncSession = Depends(get_session)) -> list[Chat]:
    return list((await session.scalars(select(Chat).where(Chat.owner_id == user.id).order_by(Chat.updated_at.desc()))).all())


@router.post("", response_model=ChatOut)
async def create_chat(payload: ChatCreate, user: User = Depends(current_user), session: AsyncSession = Depends(get_session)) -> Chat:
    chat = Chat(owner_id=user.id, collection_id=payload.collection_id, title=payload.title)
    session.add(chat)
    await session.commit()
    await session.refresh(chat)
    return chat


@router.get("/{chat_id}/messages", response_model=list[MessageOut])
async def get_messages(chat_id: str, user: User = Depends(current_user), session: AsyncSession = Depends(get_session)) -> list[Message]:
    chat = await session.scalar(select(Chat).where(Chat.id == chat_id, Chat.owner_id == user.id))
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    return list((await session.scalars(select(Message).where(Message.chat_id == chat.id).order_by(Message.created_at.asc()))).all())


@router.delete("/{chat_id}")
async def delete_chat(chat_id: str, user: User = Depends(current_user), session: AsyncSession = Depends(get_session)) -> dict:
    chat = await session.scalar(select(Chat).where(Chat.id == chat_id, Chat.owner_id == user.id))
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    await session.delete(chat)
    await session.commit()
    return {"deleted": True}


async def _has_documents(session: AsyncSession, owner_id: str, collection_id: str | None) -> bool:
    """Check if the user has any indexed chunks available."""
    stmt = select(func.count(Chunk.id)).where(Chunk.owner_id == owner_id)
    if collection_id:
        stmt = stmt.where(Chunk.collection_id == collection_id)
    count = await session.scalar(stmt)
    return (count or 0) > 0


@router.post("/stream")
async def stream_chat(
    payload: ChatMessageRequest,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> StreamingResponse:
    # ── 1. Resolve or create chat ──────────────────────────────────────────────
    if payload.chat_id:
        chat = await session.scalar(select(Chat).where(Chat.id == payload.chat_id, Chat.owner_id == user.id))
        if not chat:
            raise HTTPException(status_code=404, detail="Chat not found")
    else:
        chat = Chat(owner_id=user.id, collection_id=payload.collection_id, title=payload.message[:70] or "New chat")
        session.add(chat)
        await session.flush()

    # ── 2. Load history & save user message ───────────────────────────────────
    history_rows = list((await session.scalars(
        select(Message).where(Message.chat_id == chat.id).order_by(Message.created_at.asc())
    )).all())
    history = [{"role": r.role.value, "content": r.content} for r in history_rows[-10:]]
    session.add(Message(chat_id=chat.id, role=MessageRole.user, content=payload.message))
    await session.commit()

    # ── 3. Intent classification ───────────────────────────────────────────────
    collection_id = payload.collection_id or chat.collection_id
    has_docs = await _has_documents(session, user.id, collection_id)
    intent = classify_query(payload.message, has_documents=has_docs)

    # ── 4. Conditional retrieval ───────────────────────────────────────────────
    citations: list[Citation] = []
    web_sources: list[dict] = []
    trace: dict = {"intent": intent, "retrieval": False}

    if intent == "retrieval":
        retrieved, retrieval_trace = await HybridRetriever().retrieve(
            session=session,
            owner_id=user.id,
            query=payload.message,
            collection_id=collection_id,
            top_k=8,
            history=[r.content for r in history_rows if r.role == MessageRole.user],
        )
        trace.update(retrieval_trace)
        trace["retrieval"] = True

        for row in retrieved:
            score = float(row["score"])
            if math.isnan(score) or score < _MIN_SCORE:
                continue
            citations.append(Citation(
                document_id=row["metadata"]["document_id"],
                filename=row["metadata"]["filename"],
                page_number=int(row["metadata"]["page_number"]),
                chunk_id=row["chunk_id"],
                evidence=row["content"][:900],
                score=score,
            ))

        if not citations:
            intent = "direct"
            trace["intent"] = "direct_fallback"

    # ── 5. Stream response ─────────────────────────────────────────────────────
    llm = LLMService()

    async def event_stream():
        answer = ""
        try:
            # Web search path
            if intent == "web_search":
                collected_sources: list[dict] = []
                first = True
                async for token, results in stream_web_answer(payload.message, history, llm):
                    if first and results is not None:
                        collected_sources = [
                            {"title": r.title, "url": r.url, "snippet": r.snippet[:200], "published_date": r.published_date}
                            for r in results
                        ]
                        yield f"data: {json.dumps({'type': 'meta', 'chat_id': chat.id, 'mode': 'web_search', 'citations': [], 'web_sources': collected_sources, 'trace': trace})}\n\n"
                        first = False
                        continue
                    if token:
                        answer += token
                        yield f"data: {json.dumps({'type': 'token', 'token': token})}\n\n"
                web_sources_to_save = collected_sources
            else:
                # RAG / direct path
                yield f"data: {json.dumps({'type': 'meta', 'chat_id': chat.id, 'mode': intent, 'citations': [c.model_dump() for c in citations], 'web_sources': [], 'trace': trace})}\n\n"
                web_sources_to_save = []
                async for token in llm.stream_answer(payload.message, history, citations, mode=intent):
                    answer += token
                    yield f"data: {json.dumps({'type': 'token', 'token': token})}\n\n"

            async with AsyncSessionLocal() as write_session:
                write_session.add(Message(
                    chat_id=chat.id,
                    role=MessageRole.assistant,
                    content=answer,
                    citations=[c.model_dump() for c in citations],
                    retrieval_trace={**trace, "web_sources": web_sources_to_save},
                ))
                await write_session.commit()
        except Exception as exc:
            yield f"data: {json.dumps({'type': 'token', 'token': f'Error: {exc}'})}\n\n"
        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
