from fastapi import FastAPI, Request, Depends, status
from fastapi.responses import RedirectResponse
from typing import Optional
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from contextlib import asynccontextmanager
from app.core.config import settings
from app.core.database import engine, Base, get_db
from app.models.user import User
from app.models.category import Category
from app.models.product import Product
from app.models.order import Order, OrderItem
from app.api.deps import get_current_user_optional
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
import os

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables if they don't exist
    async with engine.begin() as conn:
        # Import models here so Base knows about them before creation
        import app.models
        await conn.run_sync(Base.metadata.create_all)
        
    # Auto-seed initial catalog and default accounts
    from app.core.database import async_session_maker
    from app.core.seed import seed_data
    async with async_session_maker() as session:
        await seed_data(session)
        
    yield

# Ensure static and templates directories exist
os.makedirs("app/static", exist_ok=True)
os.makedirs("app/templates", exist_ok=True)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    lifespan=lifespan
)

# Include Routers
from app.api.auth import router as auth_router
from app.api.products import router as products_router
from app.api.cart import router as cart_router
from app.api.orders import router as orders_router
from app.api.reviews import router as reviews_router

app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(products_router, prefix=settings.API_V1_STR)
app.include_router(cart_router, prefix=settings.API_V1_STR)
app.include_router(orders_router, prefix=settings.API_V1_STR)
app.include_router(reviews_router, prefix=settings.API_V1_STR)

# Mount static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Templates setup
templates = Jinja2Templates(directory="app/templates")

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "project": settings.PROJECT_NAME,
        "version": settings.VERSION
    }

@app.get("/")
async def root(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional)
):
    # Fetch categories
    cat_result = await db.execute(select(Category).order_by(Category.name))
    categories = cat_result.scalars().all()
    
    # Fetch initial products
    prod_result = await db.execute(
        select(Product)
        .options(selectinload(Product.category), selectinload(Product.seller))
        .order_by(Product.created_at.desc())
    )
    products = prod_result.scalars().all()
    
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "title": "OmniCart - Home",
            "user": user,
            "categories": categories,
            "products": products,
            "active_page": "shop"
        }
    )

@app.get("/auth")
async def auth_page(
    request: Request,
    user: Optional[User] = Depends(get_current_user_optional)
):
    if user:
        return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
        
    return templates.TemplateResponse(
        request,
        "auth.html",
        {
            "title": "OmniCart - Authentication",
            "user": None,
            "active_page": "auth"
        }
    )

@app.get("/orders")
async def orders_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional)
):
    if not user:
        return RedirectResponse(url="/auth", status_code=status.HTTP_303_SEE_OTHER)
        
    # Fetch orders
    orders_result = await db.execute(
        select(Order)
        .where(Order.buyer_id == user.id)
        .options(selectinload(Order.items).selectinload(OrderItem.product))
        .order_by(Order.created_at.desc())
    )
    orders = orders_result.scalars().all()
    
    return templates.TemplateResponse(
        request,
        "orders.html",
        {
            "title": "OmniCart - My Orders",
            "user": user,
            "orders": orders,
            "active_page": "orders"
        }
    )

@app.get("/seller")
async def seller_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional)
):
    if not user:
        return RedirectResponse(url="/auth", status_code=status.HTTP_303_SEE_OTHER)
        
    if user.role not in ["seller", "admin"]:
        return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
        
    # Fetch seller's products
    prod_result = await db.execute(
        select(Product)
        .where(Product.seller_id == user.id)
        .options(selectinload(Product.category))
        .order_by(Product.created_at.desc())
    )
    products = prod_result.scalars().all()
    
    # Fetch categories for product creation form
    cat_result = await db.execute(select(Category).order_by(Category.name))
    categories = cat_result.scalars().all()
    
    return templates.TemplateResponse(
        request,
        "seller.html",
        {
            "title": "OmniCart - Seller Dashboard",
            "user": user,
            "products": products,
            "categories": categories,
            "active_page": "seller"
        }
    )
