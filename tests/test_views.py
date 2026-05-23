import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio

async def test_root_page(client: AsyncClient):
    response = await client.get("/")
    assert response.status_code == 200
    assert "OmniCart" in response.text
    assert "Discover the Future of Shopping" in response.text

async def test_auth_page(client: AsyncClient):
    response = await client.get("/auth")
    assert response.status_code == 200
    assert "Welcome to OmniCart" in response.text

async def test_orders_page_redirect_anonymous(client: AsyncClient):
    # Should redirect with 303 to /auth
    response = await client.get("/orders", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/auth"

async def test_seller_page_redirect_anonymous(client: AsyncClient):
    # Should redirect with 303 to /auth
    response = await client.get("/seller", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/auth"
