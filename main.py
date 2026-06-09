from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import models, schemas
from database import SessionLocal, engine

# Tự động tạo bảng nếu chưa có
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Art Toy Cloud SaaS PoS")

# Cho phép Frontend gọi API mà không bị lỗi CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/init-db")
def init_db(db: Session = Depends(get_db)):
    """API dùng để khởi tạo dữ liệu mẫu lần đầu chạy hệ thống"""
    if not db.query(models.Tenant).filter(models.Tenant.id == "T001").first():
        db.add(models.Tenant(id="T001", name="Chi nhánh T001"))
        # Tạo hàng mẫu
        db.add(models.Product(id="P001", tenant_id="T001", name="Labubu Time to Chill", price=450000, stock=50))
        db.add(models.Product(id="P002", tenant_id="T001", name="Mokoko V3 Fall in Wild", price=550000, stock=30))
        db.add(models.Product(id="P003", tenant_id="T001", name="The Monsters Macaron", price=380000, stock=100))
        # Tạo tài khoản phân quyền
        db.add(models.User(tenant_id="T001", username="admin", password="123", role="manager"))
        db.add(models.User(tenant_id="T001", username="staff1", password="123", role="staff"))
        db.commit()
        return {"message": "Đã tạo chi nhánh T001, nhập kho và tạo tài khoản thành công!"}
    return {"message": "Dữ liệu đã tồn tại!"}

@app.post("/login")
def login(user_data: schemas.UserLogin, db: Session = Depends(get_db)):
    """API Đăng nhập và cấp Token"""
    user = db.query(models.User).filter(
        models.User.username == user_data.username, 
        models.User.password == user_data.password
    ).first()
    if not user:
        raise HTTPException(status_code=401, detail="Sai tài khoản hoặc mật khẩu!")
    
    fake_token = f"{user.username}|{user.role}|{user.tenant_id}"
    return {"message": "Đăng nhập thành công", "token": fake_token, "role": user.role, "tenant_id": user.tenant_id}

@app.post("/add-product")
def add_product(product: schemas.ProductCreate, x_token: str = Header(None), db: Session = Depends(get_db)):
    """API Thêm hàng (Yêu cầu quyền Manager)"""
    if not x_token:
        raise HTTPException(status_code=401, detail="LỖI: Chưa đăng nhập hệ thống!")
    
    role = x_token.split('|')[1]
    tenant_id = x_token.split('|')[2]
    
    if role != 'manager':
        raise HTTPException(status_code=403, detail="LỖI PHÂN QUYỀN: Chỉ Quản lý mới được thêm hàng!")
        
    db_product = models.Product(id=product.id, tenant_id=tenant_id, name=product.name, price=product.price, stock=product.stock)
    db.add(db_product)
    db.commit()
    return {"message": f"Đã nhập bé {product.name} vào kho!"}

@app.delete("/delete-product/{product_id}")
def delete_product(product_id: str, x_token: str = Header(None), db: Session = Depends(get_db)):
    """API Xóa hàng (Yêu cầu quyền Manager)"""
    if not x_token:
        raise HTTPException(status_code=401, detail="LỖI: Chưa đăng nhập hệ thống!")
    
    role = x_token.split('|')[1]
    tenant_id = x_token.split('|')[2]
    
    if role != 'manager':
        raise HTTPException(status_code=403, detail="LỖI PHÂN QUYỀN: Chỉ Quản lý mới được xóa hàng!")
        
    product = db.query(models.Product).filter(
        models.Product.id == product_id, 
        models.Product.tenant_id == tenant_id
    ).first()
    
    if not product:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm này trong kho!")
        
    db.delete(product)
    db.commit()
    return {"message": f"Đã xóa vĩnh viễn sản phẩm {product_id} khỏi hệ thống!"}

@app.post("/checkout")
def checkout(order_data: schemas.OrderCheckout, db: Session = Depends(get_db)):
    """API Xử lý Giỏ hàng và Trừ tồn kho an toàn"""
    total = 0
    for item in order_data.items:
        product = db.query(models.Product).filter(
            models.Product.id == item.product_id, 
            models.Product.tenant_id == order_data.tenant_id
        ).first()
        
        if not product:
            raise HTTPException(status_code=404, detail=f"Không tìm thấy SP {item.product_id}")
        if product.stock < item.quantity:
            raise HTTPException(status_code=400, detail=f"Sản phẩm {product.name} không đủ hàng tồn kho")
        
        product.stock -= item.quantity
        total += product.price * item.quantity
    
    new_order = models.Order(
        tenant_id=order_data.tenant_id,
        customer_name=order_data.customer_name,
        customer_email=order_data.customer_email,
        total_amount=total
    )
    db.add(new_order)
    db.commit()
    db.refresh(new_order)
    
    return {"message": "Thanh toán thành công!", "order_id": new_order.id, "total_paid": total}