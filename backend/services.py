import logging
from datetime import date, datetime, timedelta
from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

try:
    from .models import Customer, Product, Sale
except ImportError:  # pragma: no cover - compatibility for direct script execution
    from models import Customer, Product, Sale


# ==========================================
# 1. PRODUCT HELPER FUNCTION
# ==========================================
def product_for_user(db: Session, product_id: int, user):
    product = (
        db.query(Product)
        .filter(Product.id == product_id, Product.owner_id == user.id)
        .first()
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


# ==========================================
# 2. DASHBOARD & BUSINESS REPORT LOGIC
# ==========================================
def dashboard(db: Session, owner_id: int):
    today = date.today()
    
    today_sales = (
        db.query(func.coalesce(func.sum(Sale.quantity * Sale.unit_price), 0))
        .filter(
            Sale.owner_id == owner_id,
            func.date(Sale.sold_at) == today.isoformat()
        )
        .scalar()
        or 0
    )
    
    today_sale_rows = (
        db.query(
            Sale.id,
            Sale.product_id,
            Sale.quantity,
            Sale.unit_price,
            Product.purchase_price,
        )
        .join(Product, Product.id == Sale.product_id)
        .filter(
            Sale.owner_id == owner_id,
            Product.owner_id == owner_id,
            func.date(Sale.sold_at) == today.isoformat(),
        )
        .all()
    )
    
    missing_cost_product_ids = [
        row.product_id
        for row in today_sale_rows
        if row.purchase_price is None or row.purchase_price <= 0
    ]
    
    today_profit = sum(
        (row.unit_price - row.purchase_price) * row.quantity
        for row in today_sale_rows
        if row.purchase_price is not None and row.purchase_price > 0
    )
    
    logging.info(
        "dashboard_profit_inputs owner_id=%s date=%s rows=%s missing_cost_product_ids=%s calculated_profit=%s",
        owner_id,
        today.isoformat(),
        [
            {
                "sale_id": row.id,
                "product_id": row.product_id,
                "quantity": row.quantity,
                "sale_price": row.unit_price,
                "cost_price": row.purchase_price,
                "line_profit": (
                    None
                    if row.purchase_price is None
                    else (row.unit_price - row.purchase_price) * row.quantity
                ),
            }
            for row in today_sale_rows
        ],
        missing_cost_product_ids,
        today_profit,
    )
    
    credits = (
        db.query(func.coalesce(func.sum(Customer.pending_amount), 0))
        .filter(Customer.owner_id == owner_id)
        .scalar()
        or 0
    )
    
    low = [
        p
        for p in db.query(Product).filter(Product.owner_id == owner_id).all()
        if p.stock_quantity <= p.minimum_stock
    ]
    
    score = max(35, min(100, 92 - len(low) * 5 - int(credits / 1000)))
    
    logging.info(
        "dashboard_profit owner_id=%s date=%s sales=%s profit=%s",
        owner_id,
        today.isoformat(),
        today_sales,
        today_profit,
    )
    
    return {
        "today_sales": round(today_sales, 2),
        "today_profit": round(today_profit, 2),
        "pending_credits": round(credits, 2),
        "low_stock": len(low),
        "health_score": score,
        "low_stock_items": [
            {
                "id": p.id,
                "name": p.name,
                "stock": p.stock_quantity,
                "suggested_order": max(p.minimum_stock * 2 - p.stock_quantity, 1),
            }
            for p in low
        ],
    }
# ==========================================
# 3. PRODUCT FORECASTING LOGIC
# ==========================================
def forecast_product(db: Session, product: Product, owner_id: int):
    since = datetime.utcnow() - timedelta(days=30)
    sold = (
        db.query(func.coalesce(func.sum(Sale.quantity), 0))
        .filter(
            Sale.owner_id == owner_id,
            Sale.product_id == product.id,
            Sale.sold_at >= since,
        )
        .scalar()
        or 0
    )
    daily = sold / 30
    days_left = round(product.stock_quantity / daily, 1) if daily else None
    return {
        "product_id": product.id,
        "product": product.name,
        "average_daily_sales": round(daily, 2),
        "days_left": days_left,
        "suggested_order": max(round(daily * 7) - product.stock_quantity, 0),
    }


# ==========================================
# 4. AI ADVISOR & VOICE QUESTION LOGIC
# ==========================================
def advisor_answer(db: Session, question: str, owner_id: int):
    q = question.lower()
    summary = dashboard(db, owner_id)
    products = db.query(Product).filter(Product.owner_id == owner_id).all()
    customers = (
        db.query(Customer)
        .filter(Customer.owner_id == owner_id, Customer.pending_amount > 0)
        .order_by(Customer.pending_amount.desc())
        .all()
    )
    
    if any(word in q for word in ["reorder", "stock", "order", "inventory"]):
        rows = [forecast_product(db, p, owner_id) for p in products]
        urgent = [
            r
            for r in rows
            if r["suggested_order"] > 0
            or (r["days_left"] is not None and r["days_left"] <= 7)
        ]
        text = (
            "No product has a data-backed reorder requirement yet."
            if not urgent
            else "Reorder: "
            + "; ".join(
                f"{r['product']} — {r['suggested_order']} units (estimated {r['days_left']} days left)"
                for r in urgent[:4]
            )
        )
    elif any(word in q for word in ["credit", "pay", "owe", "customer"]):
        text = (
            "No customer credit is pending."
            if not customers
            else "Pending collections: "
            + "; ".join(f"{c.name} ₹{c.pending_amount:,.0f}" for c in customers[:5])
        )
    elif "profit" in q or "business" in q:
        text = (
            f"Today sales are ₹{summary['today_sales']:,.0f}, with ₹{summary['today_profit']:,.0f} profit. "
            f"Health score: {summary['health_score']}/100. {summary['low_stock']} products need stock attention."
        )
    else:
        text = (
            f"Your current business health is {summary['health_score']}/100. "
            f"Today you have ₹{summary['today_sales']:,.0f} sales and ₹{summary['pending_credits']:,.0f} pending credit. "
            f"Ask about profit, stock, or credit for a focused answer."
        )
        
    return {"answer": text, "facts": summary}