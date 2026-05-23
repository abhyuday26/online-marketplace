import pytest
import pytest_asyncio
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio

@pytest_asyncio.fixture(scope="function")
async def admin_token(client: AsyncClient) -> str:
    # Register admin
    await client.post(
        "/api/auth/register",
        json={
            "email": "admin@example.com",
            "password": "adminpassword123",
            "full_name": "Admin User",
            "role": "admin"
        }
    )
    # Login admin
    response = await client.post(
        "/api/auth/login",
        data={"username": "admin@example.com", "password": "adminpassword123"}
    )
    return response.json()["access_token"]

@pytest_asyncio.fixture(scope="function")
async def seller_token(client: AsyncClient) -> str:
    # Register seller
    await client.post(
        "/api/auth/register",
        json={
            "email": "seller@example.com",
            "password": "sellerpassword123",
            "full_name": "Seller User",
            "role": "seller"
        }
    )
    # Login seller
    response = await client.post(
        "/api/auth/login",
        data={"username": "seller@example.com", "password": "sellerpassword123"}
    )
    return response.json()["access_token"]

async def test_create_category_admin_only(client: AsyncClient, admin_token: str, seller_token: str):
    # Try as seller (should fail)
    response_seller = await client.post(
        "/api/products/categories",
        json={"name": "Electronics", "slug": "electronics", "description": "Electronic gadgets"},
        headers={"Authorization": f"Bearer {seller_token}"}
    )
    assert response_seller.status_code == 403

    # Try as admin (should succeed)
    response_admin = await client.post(
        "/api/products/categories",
        json={"name": "Electronics", "slug": "electronics", "description": "Electronic gadgets"},
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response_admin.status_code == 201
    data = response_admin.json()
    assert data["name"] == "Electronics"
    assert data["slug"] == "electronics"

async def test_create_product(client: AsyncClient, admin_token: str, seller_token: str):
    # First ensure category exists
    cat_resp = await client.post(
        "/api/products/categories",
        json={"name": "Books", "slug": "books", "description": "Literature and textbooks"},
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    category_id = cat_resp.json()["id"]

    # Create product as seller
    response = await client.post(
        "/api/products",
        json={
            "title": "FastAPI Book",
            "description": "Learn modern API development",
            "price": 29.99,
            "stock": 50,
            "category_id": category_id,
            "image_url": "http://example.com/fastapi.png"
        },
        headers={"Authorization": f"Bearer {seller_token}"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "FastAPI Book"
    assert data["price"] == 29.99
    assert data["stock"] == 50
    assert data["seller_id"] is not None

async def test_list_products_filtering(client: AsyncClient, admin_token: str, seller_token: str):
    # Setup categories
    cat_e = await client.post(
        "/api/products/categories",
        json={"name": "Elec", "slug": "elec", "description": ""},
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    cat_b = await client.post(
        "/api/products/categories",
        json={"name": "Lit", "slug": "lit", "description": ""},
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    elec_id = cat_e.json()["id"]
    lit_id = cat_b.json()["id"]

    # Setup products
    await client.post(
        "/api/products",
        json={"title": "Super Phone", "description": "Fast 5G cell phone", "price": 699.99, "stock": 10, "category_id": elec_id},
        headers={"Authorization": f"Bearer {seller_token}"}
    )
    await client.post(
        "/api/products",
        json={"title": "Novel Book", "description": "Historical fiction novel", "price": 14.99, "stock": 100, "category_id": lit_id},
        headers={"Authorization": f"Bearer {seller_token}"}
    )

    # 1. Test search filter
    resp = await client.get("/api/products?search=Phone")
    assert resp.status_code == 200
    products = resp.json()
    assert len(products) == 1
    assert products[0]["title"] == "Super Phone"

    # 2. Test category filter
    resp_cat = await client.get("/api/products?category_slug=lit")
    assert resp_cat.status_code == 200
    products_cat = resp_cat.json()
    assert len(products_cat) == 1
    assert products_cat[0]["title"] == "Novel Book"

    # 3. Test price range filter
    resp_price = await client.get("/api/products?min_price=100.00&max_price=800.00")
    assert resp_price.status_code == 200
    products_price = resp_price.json()
    assert len(products_price) == 1
    assert products_price[0]["title"] == "Super Phone"
