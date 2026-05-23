from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional, List

# Category Schemas
class CategoryBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    slug: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = Field(None, max_length=255)

class CategoryCreate(CategoryBase):
    pass

class CategoryResponse(CategoryBase):
    id: int
    
    model_config = ConfigDict(from_attributes=True)


# User/Seller Schemas for Nesting
class SellerInfo(BaseModel):
    id: int
    email: str
    full_name: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)


# Product Schemas
class ProductBase(BaseModel):
    title: str = Field(..., min_length=2, max_length=150)
    description: Optional[str] = Field(None, max_length=1000)
    price: float = Field(..., gt=0)
    stock: int = Field(..., ge=0)
    category_id: Optional[int] = None
    image_url: Optional[str] = Field(None, max_length=255)

class ProductCreate(ProductBase):
    pass

class ProductUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=2, max_length=150)
    description: Optional[str] = Field(None, max_length=1000)
    price: Optional[float] = Field(None, gt=0)
    stock: Optional[int] = Field(None, ge=0)
    category_id: Optional[int] = None
    image_url: Optional[str] = Field(None, max_length=255)

class ProductResponse(ProductBase):
    id: int
    seller_id: int
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

# Detailed Response including relations
class ProductResponseDetail(ProductResponse):
    category: Optional[CategoryResponse] = None
    seller: SellerInfo
    
    model_config = ConfigDict(from_attributes=True)
