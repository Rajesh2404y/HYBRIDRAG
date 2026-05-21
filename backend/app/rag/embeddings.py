import hashlib
import math
from typing import Iterable

from openai import AsyncOpenAI

from app.core.config import get_settings


class EmbeddingService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.client = AsyncOpenAI(api_key=self.settings.openai_api_key) if self.settings.has_openai else None

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if self.client:
            try:
                response = await self.client.embeddings.create(model=self.settings.openai_embedding_model, input=texts)
                return [item.embedding for item in response.data]
            except Exception:
                pass
        return [self._local_embedding(text) for text in texts]

    async def embed_query(self, text: str) -> list[float]:
        return (await self.embed_texts([text]))[0]

    def _local_embedding(self, text: str) -> list[float]:
        # SHA-256 used here for deterministic token bucketing (not password hashing)
        dim = self.settings.local_embedding_dim
        vector = [0.0] * dim
        tokens = text.lower().split()
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()  # noqa: S324
            idx = int.from_bytes(digest[:4], "big") % dim
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[idx] += sign
        norm = math.sqrt(sum(v * v for v in vector)) or 1.0
        return [v / norm for v in vector]


def cosine(a: Iterable[float], b: Iterable[float]) -> float:
    av = list(a)
    bv = list(b)
    return sum(x * y for x, y in zip(av, bv)) / ((sum(x * x for x in av) ** 0.5) * (sum(y * y for y in bv) ** 0.5) or 1.0)

