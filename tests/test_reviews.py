import pytest
import pytest_asyncio
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio

@pytest_asyncio.fixture(scope="function")
async def buyer_token(client: AsyncClient) -> str:
    # Register buyer
    await client.post(
        "/api/auth/register",
        json={
            "email": "reviewer@example.com",
            "password": "reviewerpass",
            "full_name": "Reviewer Buyer",
            "role": "buyer"
        }
    )
    # Login
    response = await client.post(
        "/api/auth/login",
        data={"username": "reviewer@example.com", "password": "reviewerpass"}
    )
    return response.json()["access_token"]

@pytest_asyncio.fixture(scope="function")
async def seller_token(client: AsyncClient) -> str:
    # Register seller
    await client.post(
        "/api/auth/register",
        json={
            "email": "seller2@example.com",
            "password": "sellerpassword",
            "full_name": "Seller Two",
            "role": "seller"
        }
    )
    # Login
    response = await client.post(
        "/api/auth/login",
        data={"username": "seller2@example.com", "password": "sellerpassword"}
    )
    return response.json()["access_token"]

@pytest_asyncio.fixture(scope="function")
async def product_id(client: AsyncClient, seller_token: str) -> int:
    response = await client.post(
        "/api/products",
        json={
            "title": "Reviewable Phone",
            "description": "Test reviews",
            "price": 500.00,
            "stock": 10,
            "category_id": None
        },
        headers={"Authorization": f"Bearer {seller_token}"}
    )
    return response.json()["id"]

async def test_review_not_purchased(client: AsyncClient, buyer_token: str, product_id: int):
    # Try to write review before buying
    response = await client.post(
        "/api/reviews",
        json={"product_id": product_id, "rating": 5, "comment": "Great product!"},
        headers={"Authorization": f"Bearer {buyer_token}"}
    )
    assert response.status_code == 400
    assert "You can only review products that you have successfully purchased" in response.json()["detail"]

async def test_review_after_purchase(client: AsyncClient, buyer_token: str, product_id: int):
    # 1. Add to cart
    await client.post(
        "/api/cart",
        json={"product_id": product_id, "quantity": 1},
        headers={"Authorization": f"Bearer {buyer_token}"}
    )
    
    # 2. Checkout
    await client.post(
        "/api/orders",
        json={"shipping_address": "456 Oak Lane, Seattle, WA 98101"},
        headers={"Authorization": f"Bearer {buyer_token}"}
    )

    # 3. Post Review
    response = await client.post(
        "/api/reviews",
        json={"product_id": product_id, "rating": 4, "comment": "Excellent value!"},
        headers={"Authorization": f"Bearer {buyer_token}"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["rating"] == 4
    assert data["comment"] == "Excellent value!"
    assert data["user"]["role"] == "buyer"

    # 4. Try posting duplicate review (should fail)
    response_dup = await client.post(
        "/api/reviews",
        json={"product_id": product_id, "rating": 5, "comment": "Second thoughts"},
        headers={"Authorization": f"Bearer {buyer_token}"}
    )
    assert response_dup.status_code == 400
    assert "You have already reviewed this product" in response_dup.json()["detail"]

    # 5. Fetch stats
    stats_resp = await client.get(f"/api/reviews/product/{product_id}/stats")
    assert stats_resp.status_code == 200
    stats = stats_resp.json()
    assert stats["count"] == 1
    assert stats["average_rating"] == 4.0
