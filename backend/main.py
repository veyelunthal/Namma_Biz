import logging
from contextlib import asynccontextmanager
from datetime import datetime
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, text
from sqlalchemy.orm import Session
try:
    from .database import Base, engine, get_db
    from .models import Customer, Notification, Product, Sale, User
    from .schemas import AdvisorInput, CustomerInput, LoginInput, PasswordResetInput, PaymentInput, ProductInput, RegisterInput, SaleInput
    from .security import current_user, hash_password, issue_token, verify_password
    from .services import advisor_answer, dashboard, forecast_product
except ImportError:  # pragma: no cover - compatibility for direct script execution
    from database import Base, engine, get_db
    from models import Customer, Notification, Product, Sale, User
    from schemas import AdvisorInput, CustomerInput, LoginInput, PasswordResetInput, PaymentInput, ProductInput, RegisterInput, SaleInput
    from security import current_user, hash_password, issue_token, verify_password
    from services import advisor_answer, dashboard, forecast_product

logging.basicConfig(level=logging.INFO)

def migrate_sqlite() -> None:
    if not str(engine.url).startswith("sqlite"): return
    with engine.begin() as connection:
        for table, column in [("users", "reset_token VARCHAR(128)"), ("users", "preferred_language VARCHAR(20) DEFAULT 'en'"), ("users", "business_name VARCHAR(160)"), ("products", "owner_id INTEGER"), ("customers", "owner_id INTEGER"), ("sales", "owner_id INTEGER"), ("notifications", "owner_id INTEGER")]:
            columns = {row[1] for row in connection.execute(text(f"PRAGMA table_info({table})"))}
            if column.split()[0] not in columns: connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {column}"))

@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine); migrate_sqlite(); yield

app = FastAPI(title="Namma Biz API", version="1.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

@app.options("/api/{full_path:path}")
def preflight(full_path: str):
    return {}

def product_for_user(db: Session, product_id: int, user: User) -> Product:
    product = db.query(Product).filter(Product.id == product_id, Product.owner_id == user.id).first()
    if not product: raise HTTPException(404, "Product not found")
    return product

@app.post("/api/auth/signup", status_code=201)
def signup(data: RegisterInput, db: Session = Depends(get_db)):
    email = data.email.strip().lower()
    if "@" not in email: raise HTTPException(422, "Enter a valid email address")
    if db.query(User).filter(User.email == email).first(): raise HTTPException(409, "An account with this email already exists")
    user = User(name=data.name.strip(), business_name=data.business_name.strip(), email=email, password_hash=hash_password(data.password)); db.add(user); db.commit(); db.refresh(user)
    return {"token": issue_token(user), "user": {"id": user.id, "name": user.name, "business_name": user.business_name, "email": user.email, "language": user.preferred_language}}

@app.post("/api/auth/login")
def login(data: LoginInput, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email.strip().lower()).first()
    if not user or not verify_password(data.password, user.password_hash): raise HTTPException(401, "Incorrect email or password")
    return {"token": issue_token(user), "user": {"id": user.id, "name": user.name, "business_name": user.business_name, "email": user.email, "language": user.preferred_language}}

@app.post("/api/auth/forgot-password")
def forgot_password(data: PasswordResetInput, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email.strip().lower()).first()
    if user: user.reset_token = issue_token(user); db.commit()
    return {"message": "If an account exists, password recovery instructions have been requested."}

@app.get("/api/auth/me")
def me(user: User = Depends(current_user)): return {"id": user.id, "name": user.name, "business_name": user.business_name, "email": user.email, "language": user.preferred_language}

@app.put("/api/auth/profile")
def update_profile(data: dict, user: User = Depends(current_user), db: Session = Depends(get_db)):
    name = str(data.get("name", user.name)).strip(); language = str(data.get("language", user.preferred_language))
    if len(name) < 2: raise HTTPException(422, "Name must have at least 2 characters")
    user.name, user.preferred_language = name, language; db.commit(); return {"id":user.id,"name":name,"email":user.email,"language":language}

@app.get("/api/health")
def health(): return {"status": "ok", "database": "connected", "timestamp": datetime.utcnow()}

@app.get("/api/dashboard")
def get_dashboard(user: User = Depends(current_user), db: Session = Depends(get_db)): return dashboard(db, user.id)

@app.get("/api/dashboard/sales-history")
def sales_history(days: int = 7, user: User = Depends(current_user), db: Session = Depends(get_db)):
    days = min(max(days, 1), 90)
    rows = db.query(func.date(Sale.sold_at), func.coalesce(func.sum(Sale.quantity * Sale.unit_price), 0)).filter(Sale.owner_id == user.id).group_by(func.date(Sale.sold_at)).order_by(func.date(Sale.sold_at).desc()).limit(days).all()
    return [{"day": str(day), "amount": float(amount)} for day, amount in reversed(rows)]

@app.get("/api/products")
def list_products(search: str = "", category: str = "", page: int = 1, page_size: int = 20, user: User = Depends(current_user), db: Session = Depends(get_db)):
    query = db.query(Product).filter(Product.owner_id == user.id)
    if search: query = query.filter(Product.name.ilike(f"%{search}%"))
    if category: query = query.filter(Product.category == category)
    total = query.count(); items = query.order_by(Product.name).offset((max(page,1)-1)*min(page_size,100)).limit(min(page_size,100)).all()
    return items

@app.post("/api/products", status_code=201)
def create_product(data: ProductInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    product = Product(**data.model_dump(), owner_id=user.id); db.add(product); db.commit(); db.refresh(product); return product

@app.put("/api/products/{product_id}")
def update_product(product_id: int, data: ProductInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    product = product_for_user(db, product_id, user)
    for key, value in data.model_dump().items(): setattr(product, key, value)
    db.commit(); db.refresh(product); return product

@app.delete("/api/products/{product_id}", status_code=204)
def delete_product(product_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(product_for_user(db, product_id, user)); db.commit()

@app.get("/api/forecasts")
def forecasts(user: User = Depends(current_user), db: Session = Depends(get_db)): return [forecast_product(db, product, user.id) for product in db.query(Product).filter(Product.owner_id == user.id)]

@app.get("/api/customers")
def list_customers(user: User = Depends(current_user), db: Session = Depends(get_db)): return db.query(Customer).filter(Customer.owner_id == user.id).order_by(Customer.name).all()

@app.post("/api/customers", status_code=201)
def create_customer(data: CustomerInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    customer = Customer(**data.model_dump(), owner_id=user.id); db.add(customer); db.commit(); db.refresh(customer); return customer

@app.post("/api/customers/{customer_id}/payments")
def add_payment(customer_id: int, data: PaymentInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.id == customer_id, Customer.owner_id == user.id).first()
    if not customer: raise HTTPException(404, "Customer not found")
    customer.pending_amount = max(0, customer.pending_amount - data.amount); db.commit(); db.refresh(customer); return customer

@app.post("/api/sales", status_code=201)
def create_sale(data: SaleInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    product = product_for_user(db, data.product_id, user)
    if product.stock_quantity < data.quantity: raise HTTPException(422, f"Only {product.stock_quantity} units of {product.name} are available")
    if product.purchase_price is None or product.purchase_price <= 0:
        raise HTTPException(422, f"Set a purchase price for {product.name} before recording a sale so profit can be calculated accurately")
    unit_margin = data.unit_price - product.purchase_price
    sale_profit = round(unit_margin * data.quantity, 2)
    logging.info("sale_profit product_id=%s quantity=%s unit_price=%s purchase_price=%s unit_margin=%s profit=%s owner_id=%s", product.id, data.quantity, data.unit_price, product.purchase_price, unit_margin, sale_profit, user.id)
    if unit_margin < 0:
        logging.warning("below_cost_sale product_id=%s unit_price=%s purchase_price=%s quantity=%s loss=%s owner_id=%s", product.id, data.unit_price, product.purchase_price, data.quantity, sale_profit, user.id)
    product.stock_quantity -= data.quantity
    sale = Sale(**data.model_dump(), owner_id=user.id, profit=sale_profit); db.add(sale)
    if product.stock_quantity <= product.minimum_stock: db.add(Notification(title="Low stock", body=f"{product.name} is down to {product.stock_quantity} units.", kind="low_stock", owner_id=user.id))
    db.commit(); db.refresh(sale); return sale

@app.post("/api/advisor")
def advisor(data: AdvisorInput, user: User = Depends(current_user), db: Session = Depends(get_db)): return advisor_answer(db, data.question, user.id)

@app.post("/api/voice-action")
def voice_action(data: AdvisorInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return advisor_answer(db, data.question, user.id)

@app.get("/api/notifications")
def notifications(user: User = Depends(current_user), db: Session = Depends(get_db)): return db.query(Notification).filter(Notification.owner_id == user.id).order_by(Notification.created_at.desc()).limit(30).all()

@app.get("/api/reports/daily")
def daily_report(user: User = Depends(current_user), db: Session = Depends(get_db)):
    facts = dashboard(db, user.id); return {"title":"Daily business report","generated_at":datetime.utcnow(),"summary":f"Sales ₹{facts['today_sales']:,.0f}; profit ₹{facts['today_profit']:,.0f}; health {facts['health_score']}/100.","facts":facts}
