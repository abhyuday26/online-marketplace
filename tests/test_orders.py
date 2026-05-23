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
            "email": "buyer1@example.com",
            "password": "buyerpassword",
            "full_name": "Buyer One",
            "role": "buyer"
        }
    )
    # Login
    response = await client.post(
        "/api/auth/login",
        data={"username": "buyer1@example.com", "password": "buyerpassword"}
    )
    return response.json()["access_token"]

@pytest_asyncio.fixture(scope="function")
async def seller_token(client: AsyncClient) -> str:
    # Register seller
    await client.post(
        "/api/auth/register",
        json={
            "email": "seller1@example.com",
            "password": "sellerpassword",
            "full_name": "Seller One",
            "role": "seller"
        }
    )
    # Login
    response = await client.post(
        "/api/auth/login",
        data={"username": "seller1@example.com", "password": "sellerpassword"}
    )
    return response.json()["access_token"]

@pytest_asyncio.fixture(scope="function")
async def product_id(client: AsyncClient, seller_token: str) -> int:
    # Create product as seller
    response = await client.post(
        "/api/products",
        json={
            "title": "Test Product",
            "description": "A product for testing orders",
            "price": 10.00,
            "stock": 5,
            "category_id": None
        },
        headers={"Authorization": f"Bearer {seller_token}"}
    )
    return response.json()["id"]

async def test_add_and_get_cart(client: AsyncClient, buyer_token: str, product_id: int):
    # Add to cart
    add_resp = await client.post(
        "/api/cart",
        json={"product_id": product_id, "quantity": 2},
        headers={"Authorization": f"Bearer {buyer_token}"}
    )
    assert add_resp.status_code == 201
    assert add_resp.json()["quantity"] == 2
    assert add_resp.json()["product"]["title"] == "Test Product"

    # Get cart
    get_resp = await client.get(
        "/api/cart",
        headers={"Authorization": f"Bearer {buyer_token}"}
    )
    assert get_resp.status_code == 200
    items = get_resp.json()
    assert len(items) == 1
    assert items[0]["product_id"] == product_id
    assert items[0]["quantity"] == 2

async def test_add_cart_over_stock(client: AsyncClient, buyer_token: str, product_id: int):
    # Add quantity larger than stock (stock is 5)
    response = await client.post(
        "/api/cart",
        json={"product_id": product_id, "quantity": 10},
        headers={"Authorization": f"Bearer {buyer_token}"}
    )
    assert response.status_code == 400
    assert "Only 5 items left in stock" in response.json()["detail"]

async def test_checkout_flow(client: AsyncClient, buyer_token: str, seller_token: str, product_id: int):
    # 1. Add item to cart
    await client.post(
        "/api/cart",
        json={"product_id": product_id, "quantity": 3},
        headers={"Authorization": f"Bearer {buyer_token}"}
    )

    # 2. Checkout
    checkout_resp = await client.post(
        "/api/orders",
        json={"shipping_address": "123 Main St, Seattle, WA 98101"},
        headers={"Authorization": f"Bearer {buyer_token}"}
    )
    assert checkout_resp.status_code == 201
    order = checkout_resp.json()
    assert order["total_amount"] == 30.00
    assert order["status"] == "paid"
    assert len(order["items"]) == 1
    assert order["items"][0]["product_id"] == product_id
    assert order["items"][0]["quantity"] == 3
    
    # 3. Verify cart is empty
    cart_resp = await client.get("/api/cart", headers={"Authorization": f"Bearer {buyer_token}"})
    assert len(cart_resp.json()) == 0

    # 4. Verify product stock is decremented (was 5, bought 3, should be 2)
    prod_resp = await client.get(f"/api/products/{product_id}")
    assert prod_resp.json()["stock"] == 2

    # 5. Verify seller sales record
    sales_resp = await client.get(
        "/api/orders/seller/items",
        headers={"Authorization": f"Bearer {seller_token}"}
    )
    assert sales_resp.status_code == 200
    sales = sales_resp.json()
    assert len(sales) == 1
    assert sales[0]["product_title"] == "Test Product"
    assert sales[0]["quantity"] == 3
    assert sales[0]["price_at_purchase"] == 10.00
    assert sales[0]["total_revenue"] == 30.00
