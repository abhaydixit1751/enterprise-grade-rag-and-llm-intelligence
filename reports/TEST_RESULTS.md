# Test Results

**Last updated:** 2026-12-10  
**Status:** ✅ All 15 tests passing — verified on Python 3.10.0, Windows 10

## Verified Test Run

```
============================= test session starts =============================
platform win32 -- Python 3.10.0, pytest-8.3.5, pluggy-1.7.0
asyncio: mode=auto, default_loop_scope=session
collected 15 items

tests/api/test_auth.py::test_register_and_login PASSED             [  6%]
tests/api/test_auth.py::test_duplicate_registration PASSED         [ 13%]
tests/api/test_auth.py::test_wrong_password PASSED                 [ 20%]
tests/api/test_auth.py::test_me_requires_auth PASSED               [ 26%]
tests/api/test_auth.py::test_me_with_valid_token PASSED            [ 33%]
tests/unit/test_document_processor.py::test_text_chunking PASSED   [ 40%]
tests/unit/test_document_processor.py::test_process_plain_text PASSED [ 46%]
tests/unit/test_document_processor.py::test_process_csv PASSED     [ 53%]
tests/unit/test_document_processor.py::test_chunk_metadata_is_preserved PASSED [ 60%]
tests/unit/test_document_processor.py::test_empty_document PASSED  [ 66%]
tests/unit/test_security.py::test_password_hash_and_verify PASSED  [ 73%]
tests/unit/test_security.py::test_wrong_password_fails PASSED      [ 80%]
tests/unit/test_security.py::test_access_token_roundtrip PASSED    [ 86%]
tests/unit/test_security.py::test_invalid_token_returns_none PASSED [ 93%]
tests/unit/test_security.py::test_tampered_token_returns_none PASSED [100%]

======================== 15 passed, 2 warnings in 8.45s =======================
```

## Test Coverage

| Module | Tests | Status |
|---|---|---|
| `app/core/security.py` | 5 unit tests | ✅ All passing |
| `ai/ingestion/document_processor.py` | 5 unit tests | ✅ All passing |
| `app/api/v1/endpoints/auth.py` | 5 API integration tests | ✅ All passing (SQLite in-memory) |
| Cross-tenant isolation | 0 | Planned |
| Agent routing | 0 | Planned |
| Streaming response | 0 | Planned |

## Setup Applied for Tests

The following fixes were made to get tests running without full infrastructure:

1. **Lazy DB engine** (`app/db/session.py`): Engine creation deferred to first use so importing the app doesn't require asyncpg/PostgreSQL.
2. **SQLite test backend** (`tests/conftest.py`): API integration tests use `sqlite+aiosqlite:///./test.db` instead of PostgreSQL — no asyncpg or running Postgres needed.
3. **Model pre-import in fixture** (`setup_database`): All model modules imported before `Base.metadata.create_all()` to ensure tables are registered.
4. **`pytest.ini`** (`pythonpath = . ../..`): Adds the repo root to Python path so `ai/` package is importable from `apps/api/`.
5. **Compatible dependency versions**: `pytest==8.3.5`, `pytest-asyncio==0.24.0`.

## Running Tests

```bash
cd apps/api
pip install pytest pytest-asyncio httpx sqlalchemy[asyncio] aiosqlite \
            python-jose[cryptography] passlib[bcrypt] pydantic pydantic-settings \
            python-dotenv structlog fastapi uvicorn redis aiokafka numpy \
            email-validator python-multipart pandas prometheus-fastapi-instrumentator \
            minio
pytest tests/ -v
```

## Known Test Gaps

1. No E2E tests for the document ingestion pipeline with real file types
2. No tests for LangGraph agent node routing logic
3. No tests for cross-tenant retrieval isolation (security-critical)
4. No tests for the streaming `/chat/stream` endpoint
5. No performance regression tests

## Security Tests Planned

- [ ] SQL injection attempt on document search
- [ ] JWT token tampering (✅ covered by `test_tampered_token_returns_none`)
- [ ] Cross-workspace document retrieval attempt
- [ ] Prompt injection via uploaded document content
- [ ] Rate limit enforcement
