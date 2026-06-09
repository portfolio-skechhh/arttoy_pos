from pydantic import BaseModel
from typing import List

class ItemCreate(BaseModel):
    product_id: str
    quantity: int

class OrderCheckout(BaseModel):
    tenant_id: str
    customer_name: str
    customer_email: str
    items: List[ItemCreate]

class UserLogin(BaseModel):
    username: str
    password: str

class ProductCreate(BaseModel):
    id: str
    name: str
    price: float
    stock: int