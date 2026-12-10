"""Embedding service using Sentence Transformers with caching."""
from __future__ import annotations

import asyncio
import hashlib
import json
from functools import lru_cache
from typing import List, Optional

import numpy as np

from app.core.config import settings


class EmbeddingService:
    def __init__(self, model_name: Optional[str] = None):
        self._model_name = model_name or settings.DEFAULT_EMBEDDING_MODEL
        self._model = None
        self._cache: dict = {}

    def _load_model(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
                self._model = SentenceTransformer(self._model_name)
            except Exception:
                self._model = _MockEmbedder(settings.EMBEDDING_DIMENSION)

    def _cache_key(self, text: str) -> str:
        return hashlib.md5(f"{self._model_name}:{text}".encode()).hexdigest()

    async def embed_text(self, text: str) -> List[float]:
        key = self._cache_key(text)
        if key in self._cache:
            return self._cache[key]
        embeddings = await self.embed_batch([text])
        self._cache[key] = embeddings[0]
        return embeddings[0]

    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        self._load_model()
        loop = asyncio.get_event_loop()
        embeddings = await loop.run_in_executor(
            None,
            lambda: self._model.encode(
                texts,
                batch_size=settings.EMBEDDING_BATCH_SIZE,
                show_progress_bar=False,
                normalize_embeddings=True,
            ),
        )
        # Cache results
        for text, emb in zip(texts, embeddings):
            key = self._cache_key(text)
            self._cache[key] = emb.tolist()
        return [e.tolist() for e in embeddings]

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def dimension(self) -> int:
        return settings.EMBEDDING_DIMENSION


class _MockEmbedder:
    """Deterministic mock embedding for environments without model weights."""
    def __init__(self, dim: int):
        self.dim = dim

    def encode(self, texts: List[str], **kwargs) -> np.ndarray:
        result = []
        for text in texts:
            seed = int(hashlib.md5(text.encode()).hexdigest(), 16) % (2**32)
            rng = np.random.default_rng(seed)
            vec = rng.standard_normal(self.dim).astype(np.float32)
            vec /= np.linalg.norm(vec) + 1e-10
            result.append(vec)
        return np.array(result)


_embedding_instances: dict = {}


def get_embedding_service(model_name: Optional[str] = None) -> EmbeddingService:
    key = model_name or settings.DEFAULT_EMBEDDING_MODEL
    if key not in _embedding_instances:
        _embedding_instances[key] = EmbeddingService(key)
    return _embedding_instances[key]
