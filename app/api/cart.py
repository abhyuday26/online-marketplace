from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from app.core.database import get_db
from app.models.user import User
from app.models.product import Product
from app.models.cart import CartItem
from app.schemas.order import CartItemCreate, CartItemUpdate, CartItemResponse
from app.api.deps import get_current_user
from typing import List

router = APIRouter(prefix="/cart", tags=["Shopping Cart"])

@router.get("", response_model=List[CartItemResponse])
async def get_cart(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(
        select(CartItem)
        .where(CartItem.user_id == current_user.id)
        .options(selectinload(CartItem.product))
    )
    return result.scalars().all()

@router.post("", response_model=CartItemResponse, status_code=status.HTTP_201_CREATED)
async def add_to_cart(
    cart_in: CartItemCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Verify product exists and has stock
    prod_result = await db.execute(select(Product).where(Product.id == cart_in.product_id))
    product = prod_result.scalars().first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    if product.stock < cart_in.quantity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only {product.stock} items left in stock."
        )

    # Check if item is already in cart
    cart_result = await db.execute(
        select(CartItem)
        .where(CartItem.user_id == current_user.id, CartItem.product_id == cart_in.product_id)
        .options(selectinload(CartItem.product))
    )
    existing_item = cart_result.scalars().first()

    if existing_item:
        if product.stock < (existing_item.quantity + cart_in.quantity):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot add {cart_in.quantity} more. Stock limit of {product.stock} reached."
            )
        existing_item.quantity += cart_in.quantity
        await db.commit()
        await db.refresh(existing_item)
        return existing_item
    else:
        new_item = CartItem(
            user_id=current_user.id,
            product_id=cart_in.product_id,
            quantity=cart_in.quantity
        )
        db.add(new_item)
        await db.commit()
        
        # Reload to load product relationship
        stmt = select(CartItem).where(CartItem.id == new_item.id).options(selectinload(CartItem.product))
        res = await db.execute(stmt)
        return res.scalars().first()

@router.put("/{item_id}", response_model=CartItemResponse)
async def update_cart_item(
    item_id: int,
    cart_update: CartItemUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Fetch cart item
    result = await db.execute(
        select(CartItem)
        .where(CartItem.id == item_id, CartItem.user_id == current_user.id)
        .options(selectinload(CartItem.product))
    )
    item = result.scalars().first()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart item not found"
        )
        
    # Verify stock limit
    if item.product.stock < cart_update.quantity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only {item.product.stock} items left in stock."
        )
        
    item.quantity = cart_update.quantity
    await db.commit()
    await db.refresh(item)
    return item

@router.delete("/{item_id}", status_code=status.HTTP_200_OK)
async def remove_cart_item(
    item_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(
        select(CartItem).where(CartItem.id == item_id, CartItem.user_id == current_user.id)
    )
    item = result.scalars().first()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart item not found"
        )
        
    await db.delete(item)
    await db.commit()
    return {"message": "Item removed from cart"}

@router.delete("", status_code=status.HTTP_200_OK)
async def clear_cart(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(
        select(CartItem).where(CartItem.user_id == current_user.id)
    )
    items = result.scalars().all()
    for item in items:
        await db.delete(item)
    await db.commit()
    return {"message": "Cart cleared"}
