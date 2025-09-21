from pydantic import BaseModel, Field, field_validator
from typing import List, Optional

# Схема для товара
class ProductCreate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    price: float = Field(..., gt=0, le=1000000, description="Price must be greater than 0 and less than 1,000,000")
    category_id: int
    
    @field_validator('name')
    @classmethod
    def name_cannot_be_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError('Product name cannot be empty or contain only whitespace')
        return v.strip()
    
    @field_validator('price')
    @classmethod
    def price_must_have_max_two_decimals(cls, v: float) -> float:
        if round(v, 2) != v:
            raise ValueError('Price can have maximum 2 decimal places')
        return v

class ProductResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    price: float
    category_id: int

    class Config:
        orm_mode = True

# Схема для категории
class CategoryCreate(BaseModel):
    name: str

class CategoryResponse(BaseModel):
    id: int
    name: str

    class Config:
        orm_mode = True

# Схема для пользователя
class UserCreate(BaseModel):
    username: str
    email: str
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: str

    class Config:
        orm_mode = True

# Схема для заказа
class OrderCreate(BaseModel):
    user_id: int
    product_ids: List[int]

class OrderResponse(BaseModel):
    id: int
    user_id: int
    product_ids: List[int]
    total_price: float

    class Config:
        orm_mode = True