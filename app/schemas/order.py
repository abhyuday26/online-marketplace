from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import List, Optional
from app.schemas.product import ProductResponse

# Cart Item Schemas
class CartItemBase(BaseModel):
    product_id: int
    quantity: int = Field(1, ge=1)

class CartItemCreate(CartItemBase):
    pass

class CartItemUpdate(BaseModel):
    quantity: int = Field(..., ge=1)

class CartItemResponse(CartItemBase):
    id: int
    user_id: int
    product: ProductResponse
    
    model_config = ConfigDict(from_attributes=True)


# Order Item Schemas
class OrderItemResponse(BaseModel):
    id: int
    product_id: int
    quantity: int
    price_at_purchase: float
    product: Optional[ProductResponse] = None

    model_config = ConfigDict(from_attributes=True)


# Order Schemas
class OrderCreate(BaseModel):
    shipping_address: str = Field(..., min_length=5, max_length=255)

class OrderResponse(BaseModel):
    id: int
    buyer_id: int
    total_amount: float
    status: str
    shipping_address: str
    created_at: datetime
    items: List[OrderItemResponse]

    model_config = ConfigDict(from_attributes=True)
