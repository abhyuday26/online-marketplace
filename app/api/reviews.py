from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from sqlalchemy import func
from app.core.database import get_db
from app.models.user import User
from app.models.product import Product
from app.models.order import Order, OrderItem
from app.models.review import Review
from app.schemas.review import ReviewCreate, ReviewResponse
from app.api.deps import get_current_user
from typing import List

router = APIRouter(prefix="/reviews", tags=["Reviews & Ratings"])

@router.post("", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
async def create_review(
    review_in: ReviewCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 1. Verify product exists
    prod_result = await db.execute(select(Product).where(Product.id == review_in.product_id))
    product = prod_result.scalars().first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found."
        )

    # 2. Verify user has purchased this product
    purchase_check = await db.execute(
        select(OrderItem)
        .join(Order)
        .where(Order.buyer_id == current_user.id, OrderItem.product_id == review_in.product_id, Order.status == "paid")
    )
    if not purchase_check.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You can only review products that you have successfully purchased."
        )

    # 3. Check if user already reviewed this product
    review_check = await db.execute(
        select(Review)
        .where(Review.user_id == current_user.id, Review.product_id == review_in.product_id)
    )
    if review_check.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You have already reviewed this product."
        )

    # 4. Create review
    db_review = Review(
        user_id=current_user.id,
        product_id=review_in.product_id,
        rating=review_in.rating,
        comment=review_in.comment
    )
    db.add(db_review)
    await db.commit()

    # Load relationship user for the response schema
    stmt = select(Review).where(Review.id == db_review.id).options(selectinload(Review.user))
    res = await db.execute(stmt)
    return res.scalars().first()

@router.get("/product/{product_id}", response_model=List[ReviewResponse])
async def list_reviews(product_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Review)
        .where(Review.product_id == product_id)
        .options(selectinload(Review.user))
        .order_by(Review.created_at.desc())
    )
    return result.scalars().all()

@router.get("/product/{product_id}/stats")
async def get_review_stats(product_id: int, db: AsyncSession = Depends(get_db)):
    # Verify product exists
    prod_result = await db.execute(select(Product).where(Product.id == product_id))
    if not prod_result.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
        
    stats_result = await db.execute(
        select(
            func.count(Review.id).label("count"),
            func.avg(Review.rating).label("average")
        )
        .where(Review.product_id == product_id)
    )
    stats = stats_result.first()
    return {
        "count": stats.count or 0,
        "average_rating": round(float(stats.average), 1) if stats.average else 0.0
    }
