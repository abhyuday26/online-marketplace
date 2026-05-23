from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from app.core.database import get_db
from app.models.user import User
from app.models.product import Product
from app.models.cart import CartItem
from app.models.order import Order, OrderItem
from app.schemas.order import OrderCreate, OrderResponse
from app.api.deps import get_current_user, get_current_seller
from app.core.config import settings
from typing import List

router = APIRouter(prefix="/orders", tags=["Orders & Checkout"])

@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def checkout(
    order_in: OrderCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 1. Fetch user's cart items
    cart_result = await db.execute(
        select(CartItem)
        .where(CartItem.user_id == current_user.id)
        .options(selectinload(CartItem.product))
    )
    cart_items = cart_result.scalars().all()
    
    if not cart_items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Your shopping cart is empty."
        )
        
    # 2. Validate stock and calculate total price
    total_amount = 0.0
    items_to_create = []
    
    for item in cart_items:
        product = item.product
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Product with ID {item.product_id} no longer exists."
            )
            
        if product.stock < item.quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient stock for '{product.title}'. Only {product.stock} items left."
            )
            
        item_price = product.price
        total_amount += item_price * item.quantity
        
        # Keep track of details for creating OrderItems
        items_to_create.append((product, item.quantity, item_price))
        
    # 3. Simulate payment processing
    if not settings.MOCK_PAYMENT_SUCCESS:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Mock payment processing failed. Please check payment card details."
        )
        
    # 4. Create Order and OrderItems, deduct stock (within single transaction)
    try:
        # Create core Order
        db_order = Order(
            buyer_id=current_user.id,
            total_amount=total_amount,
            status="paid",  # payment is successful
            shipping_address=order_in.shipping_address
        )
        db.add(db_order)
        await db.flush()  # Generate db_order.id
        
        # Process items
        for product, quantity, price in items_to_create:
            # Deduct stock
            product.stock -= quantity
            
            # Create OrderItem
            order_item = OrderItem(
                order_id=db_order.id,
                product_id=product.id,
                quantity=quantity,
                price_at_purchase=price
            )
            db.add(order_item)
            
        # 5. Clear the user's cart
        for item in cart_items:
            await db.delete(item)
            
        # Commit all changes atomically
        await db.commit()
        
        # Load relationships for response schema
        stmt = (
            select(Order)
            .where(Order.id == db_order.id)
            .options(
                selectinload(Order.items).selectinload(OrderItem.product)
            )
        )
        res = await db.execute(stmt)
        return res.scalars().first()
        
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Checkout failed: {str(e)}"
        )

@router.get("", response_model=List[OrderResponse])
async def list_orders(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = (
        select(Order)
        .where(Order.buyer_id == current_user.id)
        .options(
            selectinload(Order.items).selectinload(OrderItem.product)
        )
        .order_by(Order.created_at.desc())
    )
    result = await db.execute(query)
    return result.scalars().all()

@router.get("/seller/items")
async def list_seller_sales(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_seller)
):
    # Fetch all order items that belong to products created by this seller
    query = (
        select(OrderItem)
        .join(Product)
        .where(Product.seller_id == current_user.id)
        .options(selectinload(OrderItem.product), selectinload(OrderItem.order))
        .order_by(OrderItem.id.desc())
    )
    result = await db.execute(query)
    sales = result.scalars().all()
    
    # Return custom formatted response
    return [
        {
            "id": sale.id,
            "order_id": sale.order_id,
            "product_title": sale.product.title,
            "quantity": sale.quantity,
            "price_at_purchase": sale.price_at_purchase,
            "total_revenue": sale.quantity * sale.price_at_purchase,
            "status": sale.order.status,
            "created_at": sale.order.created_at,
            "shipping_address": sale.order.shipping_address
        }
        for sale in sales
    ]

@router.get("/{order_id}", response_model=OrderResponse)
async def get_order_details(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = (
        select(Order)
        .where(Order.id == order_id)
        .options(
            selectinload(Order.items).selectinload(OrderItem.product)
        )
    )
    result = await db.execute(query)
    order = result.scalars().first()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
        
    # Authorization: must be the buyer, or a seller of one of the products, or admin
    if order.buyer_id != current_user.id and current_user.role != "admin":
        # Check if current user is seller of any of the items in this order
        seller_check = False
        for item in order.items:
            if item.product.seller_id == current_user.id:
                seller_check = True
                break
        if not seller_check:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to view this order."
            )
            
    return order
