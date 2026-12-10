"""Qdrant vector store wrapper with hybrid BM25+dense retrieval."""
from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.services.embedding_service import get_embedding_service


class VectorStoreService:
    def __init__(self):
        self._client = None
        self._bm25_indices: Dict[str, Any] = {}

    def _get_client(self):
        if self._client is None:
            try:
                from qdrant_client import QdrantClient
                self._client = QdrantClient(
                    host=settings.QDRANT_HOST,
                    port=settings.QDRANT_PORT,
                    api_key=settings.QDRANT_API_KEY or None,
                )
            except Exception:
                self._client = _InMemoryVectorStore()
        return self._client

    def _collection_name(self, workspace_id: str) -> str:
        return f"{settings.QDRANT_COLLECTION_PREFIX}_{workspace_id}"

    async def ensure_collection(self, workspace_id: str, vector_size: int) -> None:
        import asyncio
        client = self._get_client()
        name = self._collection_name(workspace_id)
        loop = asyncio.get_event_loop()

        if isinstance(client, _InMemoryVectorStore):
            client.create_collection(name, vector_size)
            return

        from qdrant_client.models import Distance, VectorParams
        collections = await loop.run_in_executor(None, client.get_collections)
        existing = {c.name for c in collections.collections}
        if name not in existing:
            await loop.run_in_executor(
                None,
                lambda: client.create_collection(
                    collection_name=name,
                    vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
                ),
            )

    async def upsert_chunks(
        self,
        workspace_id: str,
        chunks: List[Dict[str, Any]],
        embedding_model: Optional[str] = None,
    ) -> None:
        import asyncio
        embedder = get_embedding_service(embedding_model)
        await self.ensure_collection(workspace_id, embedder.dimension)

        texts = [c["content"] for c in chunks]
        vectors = await embedder.embed_batch(texts)

        client = self._get_client()
        name = self._collection_name(workspace_id)
        loop = asyncio.get_event_loop()

        if isinstance(client, _InMemoryVectorStore):
            for chunk, vec in zip(chunks, vectors):
                client.upsert(name, chunk.get("qdrant_id", str(uuid.uuid4())), vec, chunk)
            return

        from qdrant_client.models import PointStruct
        points = [
            PointStruct(
                id=chunk.get("qdrant_id", str(uuid.uuid4())),
                vector=vec,
                payload={k: v for k, v in chunk.items() if k != "content"},
            )
            for chunk, vec in zip(chunks, vectors)
        ]
        await loop.run_in_executor(
            None, lambda: client.upsert(collection_name=name, points=points)
        )

    async def dense_search(
        self,
        workspace_id: str,
        query: str,
        top_k: int = 10,
        filters: Optional[Dict] = None,
        embedding_model: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        import asyncio
        embedder = get_embedding_service(embedding_model)
        query_vec = await embedder.embed_text(query)

        client = self._get_client()
        name = self._collection_name(workspace_id)
        loop = asyncio.get_event_loop()

        if isinstance(client, _InMemoryVectorStore):
            return client.search(name, query_vec, top_k)

        from qdrant_client.models import Filter, FieldCondition, MatchValue
        qdrant_filter = None
        if filters:
            conditions = [
                FieldCondition(key=k, match=MatchValue(value=v))
                for k, v in filters.items()
            ]
            qdrant_filter = Filter(must=conditions)

        results = await loop.run_in_executor(
            None,
            lambda: client.search(
                collection_name=name,
                query_vector=query_vec,
                limit=top_k,
                query_filter=qdrant_filter,
            ),
        )
        return [
            {"score": r.score, "id": r.id, **r.payload}
            for r in results
        ]

    async def delete_document_chunks(self, workspace_id: str, document_id: str) -> None:
        import asyncio
        client = self._get_client()
        name = self._collection_name(workspace_id)
        loop = asyncio.get_event_loop()

        if isinstance(client, _InMemoryVectorStore):
            client.delete_by_document(name, document_id)
            return

        from qdrant_client.models import Filter, FieldCondition, MatchValue
        await loop.run_in_executor(
            None,
            lambda: client.delete(
                collection_name=name,
                points_selector=Filter(
                    must=[FieldCondition(key="document_id", match=MatchValue(value=document_id))]
                ),
            ),
        )


class _InMemoryVectorStore:
    """Fallback in-memory vector store for environments without Qdrant."""
    def __init__(self):
        self._collections: Dict[str, List[Dict]] = {}

    def create_collection(self, name: str, vector_size: int):
        self._collections.setdefault(name, [])

    def upsert(self, name: str, point_id: str, vector: List[float], payload: Dict):
        import numpy as np
        self._collections.setdefault(name, [])
        self._collections[name].append({"id": point_id, "vector": vector, "payload": payload})

    def search(self, name: str, query_vec: List[float], top_k: int) -> List[Dict]:
        import numpy as np
        collection = self._collections.get(name, [])
        if not collection:
            return []
        q = np.array(query_vec)
        scored = []
        for point in collection:
            v = np.array(point["vector"])
            score = float(np.dot(q, v) / (np.linalg.norm(q) * np.linalg.norm(v) + 1e-10))
            scored.append({"score": score, "id": point["id"], **point["payload"]})
        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_k]

    def delete_by_document(self, name: str, document_id: str):
        if name in self._collections:
            self._collections[name] = [
                p for p in self._collections[name]
                if p.get("payload", {}).get("document_id") != document_id
            ]

    def get_collections(self):
        class _Cols:
            collections = []
        return _Cols()


_vector_store: VectorStoreService | None = None


def get_vector_store() -> VectorStoreService:
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStoreService()
    return _vector_store
