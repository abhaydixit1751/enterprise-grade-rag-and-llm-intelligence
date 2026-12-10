"""Integration tests for authentication endpoints."""
import pytest
from httpx import AsyncClient, ASGITransport


@pytest.mark.asyncio
async def test_register_and_login(test_client: AsyncClient):
    # Register
    resp = await test_client.post("/api/v1/auth/register", json={
        "email": "test@enterprise.com",
        "password": "SecurePass123!",
        "full_name": "Test User",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "test@enterprise.com"

    # Login
    resp = await test_client.post("/api/v1/auth/login", json={
        "email": "test@enterprise.com",
        "password": "SecurePass123!",
    })
    assert resp.status_code == 200
    tokens = resp.json()
    assert "access_token" in tokens
    assert "refresh_token" in tokens


@pytest.mark.asyncio
async def test_duplicate_registration(test_client: AsyncClient):
    payload = {"email": "dup@enterprise.com", "password": "Pass123!"}
    await test_client.post("/api/v1/auth/register", json=payload)
    resp = await test_client.post("/api/v1/auth/register", json=payload)
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_wrong_password(test_client: AsyncClient):
    await test_client.post("/api/v1/auth/register", json={
        "email": "badpass@enterprise.com", "password": "Correct123!"
    })
    resp = await test_client.post("/api/v1/auth/login", json={
        "email": "badpass@enterprise.com", "password": "Wrong!"
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_me_requires_auth(test_client: AsyncClient):
    resp = await test_client.get("/api/v1/auth/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_me_with_valid_token(test_client: AsyncClient, auth_headers: dict):
    resp = await test_client.get("/api/v1/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    assert "email" in resp.json()
