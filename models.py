from sqlalchemy import Column, Integer, String, Float, ForeignKey
from database import Base

class Tenant(Base):
    __tablename__ = "tenants"
    id = Column(String, primary_key=True, index=True)
    name = Column(String)

class Product(Base):
    __tablename__ = "products"
    id = Column(String, primary_key=True, index=True)
    tenant_id = Column(String, ForeignKey("tenants.id"))
    name = Column(String)
    price = Column(Float)
    stock = Column(Integer)

class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(String, ForeignKey("tenants.id"))
    customer_name = Column(String)
    customer_email = Column(String)
    total_amount = Column(Float)

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(String, ForeignKey("tenants.id"))
    username = Column(String, unique=True, index=True)
    password = Column(String)
    role = Column(String) # Phân quyền: 'manager' hoặc 'staff'