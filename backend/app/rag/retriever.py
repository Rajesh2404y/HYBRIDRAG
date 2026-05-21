import re
from collections import defaultdict

from rank_bm25 import BM25Okapi
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import Chunk, Document
from app.rag.embeddings import EmbeddingService
from app.rag.vector_store import VectorStore


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9]{2,}", text.lower())


def reciprocal_rank_fusion(ranked_lists: list[list[dict]], k: int = 60) -> list[dict]:
    scores: dict[str, float] = defaultdict(float)
    payloads: dict[str, dict] = {}
    for ranked in ranked_lists:
        for rank, item in enumerate(ranked):
            chunk_id = item["chunk_id"]
            scores[chunk_id] += 1 / (k + rank + 1)
            payloads[chunk_id] = {**payloads.get(chunk_id, {}), **item}
    fused = [{**payloads[chunk_id], "score": score} for chunk_id, score in scores.items()]
    return sorted(fused, key=lambda row: row["score"], reverse=True)


class HybridRetriever:
    def __init__(self) -> None:
        self.embeddings = EmbeddingService()
        self.vector_store = VectorStore()

    def rewrite_queries(self, query: str, history: list[str]) -> list[str]:
        base = query.strip()
        expansions = [base]
        if history:
            expansions.append(f"{history[-1]} {base}")
        if len(base.split()) <= 5:
            expansions.append(f"{base} definition explanation evidence")
        return list(dict.fromkeys(expansions))

    async def retrieve(
        self,
        session: AsyncSession,
        owner_id: str,
        query: str,
        collection_id: str | None,
        top_k: int,
        history: list[str] | None = None,
    ) -> tuple[list[dict], dict]:
        queries = self.rewrite_queries(query, history or [])
        vector_ranked: list[dict] = []
        for q in queries[:3]:
            vector_ranked.extend(self.vector_store.query(await self.embeddings.embed_query(q), owner_id, collection_id, top_k * 2))

        stmt = select(Chunk, Document.filename).join(Document, Document.id == Chunk.document_id).where(Chunk.owner_id == owner_id)
        if collection_id:
            stmt = stmt.where(Chunk.collection_id == collection_id)
        rows = (await session.execute(stmt)).all()
        chunks = [{"chunk": chunk, "filename": filename} for chunk, filename in rows]
        corpus = [tokenize(row["chunk"].content) for row in chunks]
        bm25_ranked: list[dict] = []
        if corpus:
            bm25 = BM25Okapi(corpus)
            bm25_scores = bm25.get_scores(tokenize(query))
            sorted_rows = sorted(zip(chunks, bm25_scores), key=lambda pair: pair[1], reverse=True)[: top_k * 3]
            for row, score in sorted_rows:
                chunk = row["chunk"]
                bm25_ranked.append(
                    {
                        "chunk_id": chunk.embedding_id,
                        "content": chunk.content,
                        "metadata": {
                            "document_id": chunk.document_id,
                            "collection_id": chunk.collection_id,
                            "filename": row["filename"],
                            "page_number": chunk.page_number,
                        },
                        "score": float(score),
                        "source": "bm25",
                    }
                )

        fused = reciprocal_rank_fusion([vector_ranked, bm25_ranked])
        reranked = self._rerank(query, fused)
        compressed = self._compress_context(reranked[:top_k])
        trace = {"queries": queries, "vector_hits": len(vector_ranked), "bm25_hits": len(bm25_ranked), "fusion": "rrf", "reranker": "lexical-cross-signal"}
        return compressed, trace

    def _rerank(self, query: str, rows: list[dict]) -> list[dict]:
        terms = set(tokenize(query))
        for row in rows:
            overlap = len(terms.intersection(tokenize(row.get("content", ""))))
            row["score"] = float(row.get("score", 0)) + overlap * 0.05
        return sorted(rows, key=lambda row: row["score"], reverse=True)

    def _compress_context(self, rows: list[dict]) -> list[dict]:
        compressed = []
        seen = set()
        for row in rows:
            key = (row["metadata"].get("document_id"), row["metadata"].get("page_number"), row["content"][:120])
            if key in seen:
                continue
            seen.add(key)
            row["content"] = row["content"][:1400]
            compressed.append(row)
        return compressed

