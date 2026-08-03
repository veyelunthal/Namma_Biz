from pydantic import BaseModel
from typing import Optional


# ==========================================
# 1. AUTHENTICATION SCHEMAS
# ==========================================
class SignupInput(BaseModel):
    name: str
    business_name: str
    email: str
    password: str


class LoginInput(BaseModel):
    email: str
    password: str


# ==========================================
# 2. CUSTOMER & PAYMENT SCHEMAS
# ==========================================
class PaymentInput(BaseModel):
    amount: float


class CustomerInput(BaseModel):
    name: str
    phone: Optional[str] = None
    pending_amount: float = 0
    due_date: Optional[str] = None
    notes: Optional[str] = None


class ProductInput(BaseModel):
    name: str
    category: str = "General"
    purchase_price: float = 0
    selling_price: float = 0
    stock_quantity: int = 0
    minimum_stock: int = 0
    supplier: Optional[str] = None
    expiry_date: Optional[str] = None


class ProfileInput(BaseModel):
    name: Optional[str] = None
    business_name: Optional[str] = None
    email: Optional[str] = None
    language: Optional[str] = None


# ==========================================
# 3. SALES SCHEMAS
# ==========================================
class SaleInput(BaseModel):
    product_id: int
    quantity: int
    unit_price: float
    customer_id: Optional[int] = None


# ==========================================
# 4. AI ADVISOR & VOICE SCHEMAS
# ==========================================
class AdvisorInput(BaseModel):
    question: str