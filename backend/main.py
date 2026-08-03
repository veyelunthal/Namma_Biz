import logging
from datetime import datetime
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

# ==========================================
# 1. LOCAL PROJECT IMPORTS
# ==========================================
try:
    from .database import Base, engine, get_db
    from .models import User, Customer, Sale, Notification, Product
    from .schemas import (
        SignupInput,
        LoginInput,
        PaymentInput,
        SaleInput,
        AdvisorInput,
        CustomerInput,
        ProductInput,
        ProfileInput,
    )
    from .security import (
        current_user,
        create_token,
        hash_password,
        verify_password,
    )
    from .services import product_for_user, advisor_answer, dashboard
except ImportError:  # pragma: no cover - compatibility for direct script execution
    from database import Base, engine, get_db
    from models import User, Customer, Sale, Notification, Product
    from schemas import (
        SignupInput,
        LoginInput,
        PaymentInput,
        SaleInput,
        AdvisorInput,
        CustomerInput,
        ProductInput,
        ProfileInput,
    )
    from security import (
        current_user,
        create_token,
        hash_password,
        verify_password,
    )
    from services import product_for_user, advisor_answer, dashboard


# ==========================================
# 2. INITIALIZE APP & CORS MIDDLEWARE
# ==========================================
app = FastAPI()
Base.metadata.create_all(bind=engine)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],  # Fixes OPTIONS preflight checks
    allow_headers=["*"],
)


# ==========================================
# 3. AUTHENTICATION ROUTES
# ==========================================

@app.post("/api/auth/signup")
def signup(data: SignupInput, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="An account with this email already exists"
        )

    user = User(
        name=data.name,
        business_name=data.business_name,
        email=data.email,
        password_hash=hash_password(data.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_token(user.id)
    return {"token": token, "user": user}


@app.post("/api/auth/login")
def login(data: LoginInput, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    token = create_token(user.id)
    return {"token": token, "user": user}


@app.post("/api/auth/forgot-password")
def forgot_password(data: LoginInput, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user:
        return {"message": "If an account exists, recovery instructions have been sent."}
    return {"message": "If an account exists, recovery instructions have been sent."}


# ==========================================
# 4. PRODUCT / CUSTOMER / PROFILE ROUTES
# ==========================================

@app.get("/api/products")
def list_products(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(Product)
        .filter(Product.owner_id == user.id)
        .order_by(Product.name.asc())
        .all()
    )


@app.post("/api/products", status_code=201)
def create_product(
    data: ProductInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    product = Product(owner_id=user.id, **data.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@app.delete("/api/products/{product_id}", status_code=204)
def delete_product(
    product_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    product = (
        db.query(Product)
        .filter(Product.id == product_id, Product.owner_id == user.id)
        .first()
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    db.delete(product)
    db.commit()
    return None


@app.get("/api/customers")
def list_customers(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(Customer)
        .filter(Customer.owner_id == user.id)
        .order_by(Customer.name.asc())
        .all()
    )


@app.post("/api/customers", status_code=201)
def create_customer(
    data: CustomerInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    customer = Customer(owner_id=user.id, **data.model_dump())
    db.add(customer)
    db.commit()
    db.refresh(customer)
    return customer


@app.post("/api/customers/{customer_id}/payment")
@app.post("/api/customers/{customer_id}/payments")
def add_payment(
    customer_id: int,
    data: PaymentInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    customer = (
        db.query(Customer)
        .filter(Customer.id == customer_id, Customer.owner_id == user.id)
        .first()
    )

    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    customer.pending_amount = max(0, customer.pending_amount - data.amount)
    db.commit()
    db.refresh(customer)
    return customer


@app.get("/api/auth/profile")
def get_profile(user: User = Depends(current_user)):
    return {
        "id": user.id,
        "name": user.name,
        "business_name": user.business_name,
        "email": user.email,
        "preferred_language": user.preferred_language,
    }


@app.put("/api/auth/profile")
def update_profile(
    data: ProfileInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if data.name is not None:
        user.name = data.name
    if data.business_name is not None:
        user.business_name = data.business_name
    if data.email is not None:
        user.email = data.email
    if data.language is not None:
        user.preferred_language = data.language

    db.commit()
    db.refresh(user)
    return {
        "id": user.id,
        "name": user.name,
        "business_name": user.business_name,
        "email": user.email,
        "preferred_language": user.preferred_language,
    }


# ==========================================
# 5. DASHBOARD ROUTES
# ==========================================

@app.get("/api/dashboard")
def get_dashboard(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    return dashboard(db, user.id)


@app.get("/api/dashboard/sales-history")
def get_sales_history(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(Sale)
        .filter(Sale.owner_id == user.id)
        .order_by(Sale.sold_at.desc())
        .limit(50)
        .all()
    )


# ==========================================
# 6. SALES ROUTES
# ==========================================

@app.post("/api/sales", status_code=201)
def create_sale(
    data: SaleInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    product = product_for_user(db, data.product_id, user)

    if product.stock_quantity < data.quantity:
        raise HTTPException(
            status_code=422,
            detail=f"Only {product.stock_quantity} units of {product.name} are available",
        )
    if product.purchase_price is None or product.purchase_price <= 0:
        raise HTTPException(
            status_code=422,
            detail=f"Set a purchase price for {product.name} before recording a sale so profit can be calculated accurately",
        )

    unit_margin = data.unit_price - product.purchase_price
    sale_profit = round(unit_margin * data.quantity, 2)

    logging.info(
        "sale_profit product_id=%s quantity=%s unit_price=%s purchase_price=%s unit_margin=%s profit=%s owner_id=%s",
        product.id,
        data.quantity,
        data.unit_price,
        product.purchase_price,
        unit_margin,
        sale_profit,
        user.id,
    )

    if unit_margin < 0:
        logging.warning(
            "below_cost_sale product_id=%s unit_price=%s purchase_price=%s quantity=%s loss=%s owner_id=%s",
            product.id,
            data.unit_price,
            product.purchase_price,
            data.quantity,
            sale_profit,
            user.id,
        )

    product.stock_quantity -= data.quantity
    sale = Sale(**data.model_dump(), owner_id=user.id, profit=sale_profit)
    db.add(sale)

    if product.stock_quantity <= product.minimum_stock:
        db.add(
            Notification(
                title="Low stock",
                body=f"{product.name} is down to {product.stock_quantity} units.",
                kind="low_stock",
                owner_id=user.id,
            )
        )

    db.commit()
    db.refresh(sale)
    return sale


# ==========================================
# 7. AI ADVISOR & VOICE ROUTES
# ==========================================

@app.post("/api/advisor")
def advisor(
    data: AdvisorInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    return advisor_answer(db, data.question, user.id)


@app.post("/api/voice-action")
def voice_action(
    data: AdvisorInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    return advisor_answer(db, data.question, user.id)


# ==========================================
# 8. NOTIFICATIONS & DAILY REPORT ROUTES
# ==========================================

@app.get("/api/notifications")
def notifications(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(Notification)
        .filter(Notification.owner_id == user.id)
        .order_by(Notification.created_at.desc())
        .limit(30)
        .all()
    )


@app.get("/api/reports/daily")
def daily_report(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    facts = dashboard(db, user.id)
    return {
        "title": "Daily business report",
        "generated_at": datetime.utcnow(),
        "summary": f"Sales ₹{facts['today_sales']:,.0f}; profit ₹{facts['today_profit']:,.0f}; health {facts['health_score']}/100.",
        "facts": facts,
    }
