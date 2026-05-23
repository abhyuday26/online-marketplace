import pytest
from httpx import AsyncClient

# Mark all tests in this file as async for pytest-asyncio
pytestmark = pytest.mark.asyncio

async def test_register_user(client: AsyncClient):
    response = await client.post(
        "/api/auth/register",
        json={
            "email": "buyer@example.com",
            "password": "securepassword123",
            "full_name": "John Buyer",
            "role": "buyer"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "buyer@example.com"
    assert data["full_name"] == "John Buyer"
    assert data["role"] == "buyer"
    assert "id" in data
    assert "created_at" in data

async def test_register_duplicate_email(client: AsyncClient):
    # Register once
    await client.post(
        "/api/auth/register",
        json={
            "email": "duplicate@example.com",
            "password": "password123",
            "full_name": "First User",
            "role": "buyer"
        }
    )
    
    # Register again with same email
    response = await client.post(
        "/api/auth/register",
        json={
            "email": "duplicate@example.com",
            "password": "newpassword123",
            "full_name": "Second User",
            "role": "seller"
        }
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "A user with this email address already exists."

async def test_login_user(client: AsyncClient):
    # Ensure user exists
    await client.post(
        "/api/auth/register",
        json={
            "email": "login@example.com",
            "password": "loginpassword",
            "full_name": "Login User",
            "role": "buyer"
        }
    )
    
    # Login via standard form fields
    response = await client.post(
        "/api/auth/login",
        data={
            "username": "login@example.com",
            "password": "loginpassword"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    
    # Verify cookie was set
    assert "access_token" in response.cookies

async def test_login_incorrect_password(client: AsyncClient):
    response = await client.post(
        "/api/auth/login",
        data={
            "username": "login@example.com",
            "password": "wrongpassword"
        }
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Incorrect email or password"

async def test_get_current_user(client: AsyncClient):
    # Create and login
    await client.post(
        "/api/auth/register",
        json={
            "email": "me@example.com",
            "password": "mypassword",
            "full_name": "Me User",
            "role": "seller"
        }
    )
    
    login_response = await client.post(
        "/api/auth/login",
        data={
            "username": "me@example.com",
            "password": "mypassword"
        }
    )
    token = login_response.json()["access_token"]
    
    # Call /me endpoint with Header authorization
    response = await client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "me@example.com"
    assert data["role"] == "seller"

    # Call /me endpoint using Cookie authorization (simulate browser)
    # Clear client headers and pass via cookies parameter
    response_cookie = await client.get("/api/auth/me", cookies={"access_token": token})
    assert response_cookie.status_code == 200
    assert response_cookie.json()["email"] == "me@example.com"
