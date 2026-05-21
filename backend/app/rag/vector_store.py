from app.core.config import get_settings


class VectorStore:
    def __init__(self) -> None:
        import chromadb

        settings = get_settings()
        self.client = chromadb.PersistentClient(path=str(settings.chroma_dir))
        self.collection = self.client.get_or_create_collection(
            name="enterprise_chunks",
            metadata={"hnsw:space": "cosine"},
        )

    def upsert(self, ids: list[str], embeddings: list[list[float]], documents: list[str], metadatas: list[dict]) -> None:
        self.collection.upsert(ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas)

    def query(self, embedding: list[float], owner_id: str, collection_id: str | None, top_k: int) -> list[dict]:
        where: dict = {"owner_id": owner_id}
        if collection_id:
            where = {"$and": [{"owner_id": owner_id}, {"collection_id": collection_id}]}
        count = self.collection.count()
        if count == 0:
            return []
        try:
            result = self.collection.query(query_embeddings=[embedding], n_results=min(top_k, count), where=where)
        except Exception:
            return []
        rows = []
        for idx, chunk_id in enumerate(result.get("ids", [[]])[0]):
            distance = result.get("distances", [[]])[0][idx] if result.get("distances") else 1
            rows.append(
                {
                    "chunk_id": chunk_id,
                    "content": result.get("documents", [[]])[0][idx],
                    "metadata": result.get("metadatas", [[]])[0][idx],
                    "score": max(0.0, 1.0 - float(distance)),
                    "source": "vector",
                }
            )
        return rows

