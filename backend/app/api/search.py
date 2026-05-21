import math
import re

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user
from app.db.session import get_session
from app.models.entities import User
from app.rag.retriever import HybridRetriever
from app.schemas.api import SearchRequest, SearchResult

router = APIRouter()


def confidence(score: float) -> str:
    if score >= 0.08:
        return "high"
    if score >= 0.035:
        return "medium"
    return "low"


def highlights(query: str, content: str) -> list[str]:
    terms = [re.escape(term) for term in query.split() if len(term) > 2]
    if not terms:
        return [content[:220]]
    pattern = re.compile("|".join(terms), re.I)
    matches = []
    for match in pattern.finditer(content):
        start = max(0, match.start() - 80)
        end = min(len(content), match.end() + 120)
        matches.append(content[start:end])
        if len(matches) == 3:
            break
    return matches or [content[:220]]


@router.post("", response_model=list[SearchResult])
async def semantic_search(payload: SearchRequest, user: User = Depends(current_user), session: AsyncSession = Depends(get_session)) -> list[SearchResult]:
    rows, _ = await HybridRetriever().retrieve(session, user.id, payload.query, payload.collection_id, payload.top_k)
    results = []
    for row in rows:
        meta = row["metadata"]
        score = float(row["score"])
        results.append(
            SearchResult(
                chunk_id=row["chunk_id"],
                document_id=meta["document_id"],
                filename=meta["filename"],
                page_number=int(meta["page_number"]),
                content=row["content"],
                score=score if not math.isnan(score) else 0.0,
                confidence=confidence(score),
                highlights=highlights(payload.query, row["content"]),
            )
        )
    return results

