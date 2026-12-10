# Enterprise RAG Platform

**Enterprise-grade Agentic RAG & Multimodal LLM Intelligence Platform**

A production-oriented, full-stack AI platform that lets organizations upload, organize, search, and query a multimodal document library using a stateful LangGraph-based agentic RAG pipeline.

---

## Features

- **Multimodal Ingestion** — PDF, DOCX, TXT, Markdown, CSV, XLSX, PNG, JPG, WEBP with OCR
- **Agentic RAG** — LangGraph workflow: classify → plan → decompose → rewrite → retrieve → rerank → validate → respond → cite
- **Hybrid Retrieval** — BM25 + dense vector search with Reciprocal Rank Fusion and cross-encoder reranking
- **Streaming Chat** — SSE-based streaming with source citations, confidence scores, and agent traces
- **Knowledge Bases** — Configurable per-KB chunking, embedding, and retrieval settings
- **Multi-Provider LLM** — OpenAI, Anthropic, Gemini, Ollama (local) with automatic mock fallback for dev
- **Enterprise Auth** — JWT, RBAC (5 roles), organization/workspace isolation, audit logs
- **LLMOps** — Langfuse traces, RAGAS + DeepEval evaluation, Prometheus metrics, Grafana dashboards
- **Admin Dashboard** — User management, system health, job monitoring, audit logs
- **One-command local dev** — Docker Compose brings up the full stack

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | Next.js 15, TypeScript, Tailwind CSS, shadcn/ui, Framer Motion, Recharts, TanStack Query, Zustand |
| Backend | Python 3.10, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic |
| AI | LangChain, LangGraph, Sentence Transformers, Cross-Encoder, BM25, Qdrant |
| Storage | PostgreSQL, Qdrant, Redis, MinIO/S3, Kafka |
| Evaluation | RAGAS, DeepEval, Langfuse, OpenTelemetry |
| Infrastructure | Docker, Kubernetes, Helm, Terraform, GitHub Actions |

## Quick Start

```bash
# 1. Clone and configure
git clone <repo>
cd enterprise-llm
cp .env.example .env
# Edit .env with your LLM API keys

# 2. Start infrastructure services
docker-compose up -d postgres redis qdrant kafka minio

# 3. Install dependencies
cd apps/api && pip install -r requirements.txt
cd apps/web && npm install

# 4. Run migrations
cd apps/api && alembic upgrade head

# 5. Start the application
# Terminal 1 — Backend
cd apps/api && uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend
cd apps/web && npm run dev

# Terminal 3 — Background worker
cd apps/worker && python -m app.main
```

Then open:
- **Frontend** → http://localhost:3000
- **API Docs** → http://localhost:8000/docs
- **Kafka UI** → http://localhost:8080
- **MinIO Console** → http://localhost:9001
- **Grafana** → http://localhost:3003

## Full Docker Compose

```bash
cp .env.example .env
docker-compose up -d
```

## Project Structure

```
enterprise-llm/
├── apps/
│   ├── api/          # FastAPI backend
│   ├── web/          # Next.js frontend
│   └── worker/       # Kafka document processor
├── ai/
│   ├── graphs/       # LangGraph RAG workflow
│   └── ingestion/    # Document parsing pipeline
├── infrastructure/
│   ├── docker/
│   ├── kubernetes/
│   ├── terraform/    # AWS infrastructure
│   └── monitoring/   # Prometheus, Grafana, OTel
├── docs/             # Technical documentation
├── reports/          # Project reports
└── tests/            # Shared test utilities
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [API Reference](docs/API_REFERENCE.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [AI Pipeline](docs/AI_PIPELINE.md)
- [Security](docs/SECURITY.md)
- [Deployment](docs/DEPLOYMENT.md)
- [Development](docs/DEVELOPMENT.md)

## Default Credentials (Local Dev)

| Service | Username | Password |
|---|---|---|
| MinIO | minioadmin | minioadmin |
| Grafana | admin | admin |
| PostgreSQL | postgres | postgres |

## License

MIT
