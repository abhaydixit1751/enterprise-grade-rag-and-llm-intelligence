# Architecture

## System Overview

The platform uses a modular service architecture with clear separation between:

1. **Frontend Application** (Next.js) — user-facing SPA
2. **API Gateway** (FastAPI) — REST + SSE, auth enforcement
3. **Background Worker** — Kafka consumer for async document processing
4. **AI Layer** — LangGraph agent, retrieval, embeddings, reranking
5. **Storage** — PostgreSQL (relational), Qdrant (vectors), Redis (cache), MinIO/S3 (files), Kafka (events)
6. **Observability** — Prometheus, Grafana, OpenTelemetry, Langfuse

```mermaid
graph TB
    Browser["Browser / Frontend (Next.js)"]
    API["FastAPI Backend :8000"]
    Worker["Background Worker"]
    DB[(PostgreSQL)]
    Vec[(Qdrant)]
    Cache[(Redis)]
    Store[(MinIO / S3)]
    MQ[(Kafka)]
    LLM["LLM Providers\nOpenAI · Anthropic · Gemini · Ollama"]
    Prom[Prometheus]
    Graf[Grafana]
    Langf[Langfuse]

    Browser -->|REST / SSE| API
    API -->|Write doc metadata| DB
    API -->|Upload file| Store
    API -->|Publish event| MQ
    Worker -->|Consume event| MQ
    Worker -->|Download file| Store
    Worker -->|Parse + chunk| Worker
    Worker -->|Embed + upsert| Vec
    Worker -->|Update status| DB
    API -->|Query| DB
    API -->|Vector search| Vec
    API -->|Cache| Cache
    API -->|LLM call| LLM
    API -->|Metrics| Prom
    Prom -->|Dashboards| Graf
    API -->|Traces| Langf
```

## Data Flow — Document Ingestion

```
User uploads file
  → API validates (type, size, dedup hash)
  → File stored in MinIO/S3
  → Document record created in PostgreSQL (status=UPLOADED)
  → Ingestion event published to Kafka
  → Worker consumes event
  → Worker downloads file
  → Parser selected by extension (PDF→PyMuPDF, DOCX→python-docx, etc.)
  → OCR applied if needed (Tesseract)
  → Document chunked (configurable size/overlap)
  → Embeddings generated in batches (Sentence Transformers)
  → Chunk records saved to PostgreSQL
  → Vectors upserted to Qdrant with metadata payload
  → Document status updated to INDEXED
```

## Data Flow — Query

```
User sends chat message
  → Chat endpoint validates auth and workspace
  → RAG service invokes LangGraph graph
  → query_classifier → query_planner → query_decomposer → query_rewriter
  → bm25_retriever + dense_retriever (parallel)
  → hybrid_merger (Reciprocal Rank Fusion)
  → reranker (cross-encoder)
  → context_compressor (top-5)
  → evidence_validator (retry if empty)
  → response_generator (LLM with cited context)
  → citation_validator
  → Response streamed back via SSE
  → Message + citations saved to PostgreSQL
  → Usage record created
```

## Security Boundaries

- All retrieval is filtered by `workspace_id` — cross-tenant access is impossible at the query level
- Document content is treated as untrusted data — it never modifies system prompts or grants permissions
- JWT tokens are validated on every request; refresh tokens are single-use
- Provider API keys are stored as environment variables and never returned through any API endpoint

## Scalability

- API scales horizontally via HPA (CPU/memory triggered)
- Workers scale via Kafka consumer group rebalancing
- Qdrant supports sharding for large vector collections
- PostgreSQL scales via RDS read replicas
- Redis handles rate limiting and query caching
