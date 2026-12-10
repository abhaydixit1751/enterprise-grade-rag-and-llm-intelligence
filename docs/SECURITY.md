# Security

## Authentication

- **JWT access tokens** (HS256, 30-minute expiry)
- **Refresh tokens** (30-day expiry, stored client-side)
- **Passwords** hashed with bcrypt (12 rounds)
- Tokens are decoded and validated on every protected request

## Authorization (RBAC)

| Role | Capabilities |
|---|---|
| `SUPER_ADMIN` | Full system access, user management |
| `ORGANIZATION_ADMIN` | Manage own organization and workspaces |
| `WORKSPACE_ADMIN` | Manage own workspace, documents, KBs |
| `MEMBER` | Read/write documents and chat in assigned workspace |
| `VIEWER` | Read-only access |

RBAC is enforced at the **backend** on every endpoint, not just the UI.

## Tenant Isolation

Every database query that touches user data includes a `workspace_id` filter. Cross-workspace access through the API is architecturally impossible — the filter is applied at the SQL level, not in application logic that could be bypassed.

Qdrant vector searches include a `workspace_id` metadata filter, ensuring retrieval cannot surface content from another organization's documents.

## Prompt Injection Defense

Uploaded document content is treated as **untrusted data**:
- It is passed to the LLM as context in the user message, never in the system prompt
- The system prompt is static and hard-coded; it cannot be modified by retrieved content
- Tool execution requires explicit, server-side permission checks — a document cannot trigger tool calls

## Input Validation

- File type validation (extension + MIME type)
- Upload size limits (configurable, default 100MB)
- Request body validation via Pydantic schemas
- Parameterized SQL queries via SQLAlchemy ORM (no raw SQL injection surface)

## API Security

- CORS configured to allow only specified origins
- Rate limiting via Redis (configurable per-minute limit)
- Signed pre-signed URLs for document downloads (time-limited)
- Internal stack traces never returned to clients (global exception handler)
- Secure HTTP headers (X-Frame-Options, X-Content-Type-Options, etc.)

## Secret Management

- All secrets stored as environment variables
- Provider API keys never returned through any API endpoint
- `.env` file is git-ignored; `.env.example` contains only placeholders
- Production secrets managed via AWS Secrets Manager or Kubernetes Secrets

## Audit Logging

Every sensitive action (login, document upload, delete, role change) is recorded in the `audit_logs` table with:
- User ID
- Action
- Resource type and ID
- IP address
- Success/failure status
- Timestamp

## Threat Model

| Threat | Mitigation |
|---|---|
| Stolen JWT | Short expiry (30min), refresh token rotation |
| SQL injection | ORM with parameterized queries |
| XSS | React escaping, CSP headers |
| SSRF | No user-controlled URL fetching |
| Prompt injection via documents | System prompt isolation, context-only injection |
| Cross-tenant data leak | workspace_id filter on all queries |
| Credential exposure | Env vars, never in code or API responses |
| Brute force | Rate limiting per IP |
