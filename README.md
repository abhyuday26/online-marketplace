# OmniCart - Glassmorphic Online Marketplace

OmniCart is a next-generation, high-performance, and visually stunning Amazon-like online marketplace backend and integrated web dashboard. It is powered by **FastAPI**, **SQLAlchemy** (with full asynchronous database operations), and **PostgreSQL/SQLite**.

The interface is styled with customized, vibrant **Vanilla CSS** featuring **glassmorphism**, responsive cards, sliding drawers, and fluid animations.

---

## Features

- **JWT Authentication & Security**: Password hashing (`bcrypt`) and session token authorization via HTTP headers or browser cookies.
- **Product Catalog & Instant Search**: Pagination, categorization sidebar, price filters, and database-level text queries.
- **Interactive Shopping Cart**: Dynamic slide-out cart drawer, live count indicators, and real-time quantity modifiers.
- **Atomic Checkout & Orders**: Transaction-safe orders checkout verifying stock availability before updating quantities.
- **Mock Payment Simulation**: Simulates a payment gateway sequence with progress overlays and confirmation screens.
- **Customer Reviews & Ratings**: Verification restriction limiting product reviews to customers who have actually purchased the item, and calculating average star ratings.
- **Seller Dashboard**: Tracks metrics (items sold, total revenue), lists current inventory, and creates new listings dynamically.
- **Seed Data Lifecycle**: Auto-populates categories, accounts, and rich product listings with premium generated static images on first startup.

---

## Pre-seeded Credentials

When you start the application for the first time, it will automatically register three default accounts for you to play with:

| Account Type | Email | Password | Role |
|:---|:---|:---|:---|
| **Buyer** | `buyer@example.com` | `buyer123` | Can buy products, add to cart, write reviews |
| **Seller** | `seller@example.com` | `seller123` | Can list new products, view revenue metrics |
| **Admin** | `admin@example.com` | `admin123` | Full access, can add categories |

---

## Local Installation & Startup

### Prerequisites

Ensure you have Python 3.10+ installed.

### Setup

1. **Clone/Open the workspace** in the project directory.
2. **Install dependencies** using `uv` (recommended) or standard `pip`:
   ```bash
   # Using uv (extremely fast)
   uv pip install -r requirements.txt

   # Using standard pip
   pip install -r requirements.txt
   ```
3. **Run the development server**:
   ```bash
   uv run uvicorn app.main:app --reload
   ```
4. **Open the browser**:
   - Access the marketplace: [http://localhost:8000/](http://localhost:8000/)
   - Access the interactive OpenAPI Swagger docs: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## Running the Automated Test Suite

To execute the test suite (13 unit and integration tests verifying authentication, product search, cart operations, transaction rollback, and review constraints):

```bash
uv run python -m pytest
```
