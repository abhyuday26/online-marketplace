from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional

class ReviewBase(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = Field(None, max_length=500)

class ReviewCreate(ReviewBase):
    product_id: int

class ReviewUserInfo(BaseModel):
    id: int
    full_name: Optional[str] = None
    role: str

    model_config = ConfigDict(from_attributes=True)

class ReviewResponse(ReviewBase):
    id: int
    user_id: int
    created_at: datetime
    user: ReviewUserInfo

    model_config = ConfigDict(from_attributes=True)
