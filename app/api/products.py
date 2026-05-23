from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from app.core.database import get_db
from app.models.user import User
from app.models.category import Category
from app.models.product import Product
from app.schemas.product import (
    CategoryCreate, CategoryResponse,
    ProductCreate, ProductUpdate, ProductResponse, ProductResponseDetail
)
from app.api.deps import get_current_user, get_current_seller, get_current_admin
from typing import List, Optional

router = APIRouter(prefix="/products", tags=["Products & Catalog"])

# --- CATEGORY ENDPOINTS ---

@router.get("/categories", response_model=List[CategoryResponse])
async def list_categories(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Category).order_by(Category.name))
    return result.scalars().all()

@router.post("/categories", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(
    category_in: CategoryCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin)  # Only admin can create categories
):
    # Check if category exists
    result = await db.execute(select(Category).where(Category.slug == category_in.slug))
    if result.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Category with this slug already exists."
        )
    
    db_category = Category(**category_in.model_dump())
    db.add(db_category)
    await db.commit()
    await db.refresh(db_category)
    return db_category


# --- PRODUCT ENDPOINTS ---

@router.get("", response_model=List[ProductResponseDetail])
async def list_products(
    category_slug: Optional[str] = None,
    search: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    skip: int = 0,
    limit: int = 20,
    db: AsyncSession = Depends(get_db)
):
    # Base query, joining seller and category to return full details
    query = select(Product).options(
        selectinload(Product.category),
        selectinload(Product.seller)
    )
    
    # Apply category filter
    if category_slug:
        cat_result = await db.execute(select(Category).where(Category.slug == category_slug))
        category = cat_result.scalars().first()
        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Category not found"
            )
        query = query.where(Product.category_id == category.id)
        
    # Apply ILIKE search filter
    if search:
        query = query.where(
            (Product.title.ilike(f"%{search}%")) |
            (Product.description.ilike(f"%{search}%"))
        )
        
    # Apply price range filters
    if min_price is not None:
        query = query.where(Product.price >= min_price)
    if max_price is not None:
        query = query.where(Product.price <= max_price)
        
    # Apply pagination and order by creation date
    query = query.order_by(Product.created_at.desc()).offset(skip).limit(limit)
    
    result = await db.execute(query)
    return result.scalars().all()

@router.get("/{product_id}", response_model=ProductResponseDetail)
async def get_product(product_id: int, db: AsyncSession = Depends(get_db)):
    query = select(Product).where(Product.id == product_id).options(
        selectinload(Product.category),
        selectinload(Product.seller)
    )
    result = await db.execute(query)
    product = result.scalars().first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    return product

@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(
    product_in: ProductCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_seller)  # Seller or Admin role
):
    # Verify category exists if provided
    if product_in.category_id is not None:
        cat_result = await db.execute(select(Category).where(Category.id == product_in.category_id))
        if not cat_result.scalars().first():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Category not found"
            )
            
    db_product = Product(
        **product_in.model_dump(),
        seller_id=current_user.id
    )
    db.add(db_product)
    await db.commit()
    await db.refresh(db_product)
    return db_product

@router.put("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int,
    product_update: ProductUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_seller)
):
    # Retrieve product
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalars().first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
        
    # Check permissions: must be the seller who created it, or admin
    if product.seller_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to update this product."
        )
        
    # Validate category update if provided
    if product_update.category_id is not None:
        cat_result = await db.execute(select(Category).where(Category.id == product_update.category_id))
        if not cat_result.scalars().first():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Category not found"
            )
            
    # Apply updates
    update_data = product_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(product, key, value)
        
    await db.commit()
    await db.refresh(product)
    return product

@router.delete("/{product_id}", status_code=status.HTTP_200_OK)
async def delete_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_seller)
):
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalars().first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
        
    # Permissions check
    if product.seller_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to delete this product."
        )
        
    await db.delete(product)
    await db.commit()
    return {"message": "Product successfully deleted"}
