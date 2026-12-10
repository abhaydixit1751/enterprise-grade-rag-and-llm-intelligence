# Security Assessment

## Summary

| Category | Status |
|---|---|
| Authentication | Implemented (JWT, bcrypt) |
| Authorization | Implemented (RBAC, 5 roles) |
| Tenant Isolation | Implemented (workspace_id filter) |
| Prompt Injection | Mitigated (system prompt isolation) |
| Input Validation | Implemented (Pydantic, file type checks) |
| Secret Management | Implemented (env vars only) |
| Audit Logging | Implemented (audit_logs table) |
| Rate Limiting | Configured (Redis-backed, per-minute) |
| SQL Injection | Mitigated (SQLAlchemy ORM, no raw SQL) |
| XSS | Mitigated (React escaping, CSP planned) |
| SSRF | No user-controlled URL fetching |

## Security Controls Verified by Design

### 1. Cross-Tenant Isolation
Every database query that returns document content, chunks, conversations, or analytics data includes a `workspace_id` equality filter. This is applied at the ORM query level and cannot be bypassed by user input.

### 2. Prompt Injection Defense
Document content is passed to the LLM exclusively in the user message context, formatted as `[Source N]: <content>`. The system prompt is a hard-coded string that:
- Cannot be modified by document content
- Cannot grant permissions
- Cannot trigger tool calls
- Does not execute any user-supplied text as instructions

### 3. API Key Security
Provider API keys (OpenAI, Anthropic) are:
- Loaded from environment variables at startup
- Never stored in the database
- Never returned in any API response
- Not accessible via the `/settings` endpoint

### 4. File Upload Security
- Extension allowlist (not denylist)
- File content type validation
- Maximum file size enforced before reading content
- Content hash deduplication prevents re-processing identical files
- Files stored in object storage with generated keys (not user-supplied filenames)

## Outstanding Security Items

- [ ] CSP headers not yet configured
- [ ] File MIME type validation (not just extension)
- [ ] Refresh token server-side revocation (currently stateless)
- [ ] API key rotation mechanism
- [ ] Security dependency scan in CI (Trivy configured; results not reviewed)
- [ ] Penetration testing not performed

## Threat Model Assumptions

1. The LLM provider endpoints (OpenAI, Anthropic) are trusted.
2. The PostgreSQL and Qdrant databases are in a private network not accessible from the internet.
3. The Kafka cluster is in a private network.
4. TLS termination occurs at the load balancer; internal traffic is unencrypted (acceptable within private VPC).
