# Changelog

All notable changes to the Enterprise RAG Platform are documented here.

## [1.0.0] — 2024-12-10

### Added

#### Backend
- FastAPI application with async SQLAlchemy, Alembic migrations, and Pydantic v2
- JWT authentication with access + refresh token rotation
- RBAC with 5 roles: SUPER_ADMIN, ORGANIZATION_ADMIN, WORKSPACE_ADMIN, MEMBER, VIEWER
- Full REST API: auth, documents, knowledge bases, chat, agents, analytics, admin
- Server-Sent Events streaming endpoint for chat
- Object storage abstraction supporting MinIO and AWS S3
- Kafka producer with in-memory fallback for environments without Kafka

#### AI Pipeline
- Multimodal document processor: PDF (PyMuPDF), DOCX (python-docx), CSV/XLSX (pandas), images (Tesseract OCR)
- Fixed-size chunking with configurable size and overlap
- Sentence Transformer embedding service with mock fallback
- Qdrant vector store with in-memory fallback
- LangGraph 12-node agentic RAG graph
- Hybrid retrieval: BM25 sparse + dense vector + Reciprocal Rank Fusion
- Cross-encoder reranking
- Citation extraction ([Source N] mapping)
- LLM provider abstraction: OpenAI, Anthropic, Ollama, Mock

#### Background Worker
- Kafka consumer for async document ingestion
- In-process fallback queue for dev without Kafka
- Full processing pipeline: download → parse → chunk → embed → index

#### Frontend
- Next.js 15 App Router with TypeScript and Tailwind CSS
- Professional landing page with features, pricing, FAQ
- Authentication pages (login, register) with form validation
- Dashboard layout with sidebar navigation
- Overview dashboard with real-time metrics
- Chat workspace with streaming, citations, KB selector
- Document management with drag-and-drop upload
- Analytics dashboard with Recharts visualizations
- Agent traces page with expandable execution steps
- Settings page

#### Infrastructure
- Full Docker Compose stack (12 services)
- Dockerfiles for API, Frontend, Worker
- Prometheus + Grafana monitoring stack
- OpenTelemetry Collector
- Kubernetes deployment manifests and HPA
- Terraform AWS infrastructure (VPC, RDS, ElastiCache, ECR, S3, ECS)
- GitHub Actions CI and CD pipelines

#### Documentation
- README with quick-start guide
- Architecture documentation with Mermaid diagrams
- Security documentation with threat model
- AI pipeline documentation
- Deployment guide
- Final project report
- Test results and security assessment

### Technical Decisions
- LangGraph chosen over LangChain agents for stateful, inspectable workflows
- Qdrant over pgvector for production-scale vector search with filtering
- Kafka over Redis queues for durable, replay-capable event streaming
- MinIO as local S3-compatible storage for zero-cloud-cost development
- Mock providers for all AI dependencies to enable CI without API keys
