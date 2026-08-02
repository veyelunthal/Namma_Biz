from datetime import datetime
from pydantic import BaseModel, Field

class ProductInput(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    category: str = "General"
    purchase_price: float = Field(ge=0)
    selling_price: float = Field(ge=0)
    stock_quantity: int = Field(ge=0)
    minimum_stock: int = Field(ge=0)
    supplier: str | None = None
    expiry_date: str | None = None

class CustomerInput(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    phone: str | None = None
    pending_amount: float = Field(default=0, ge=0)
    due_date: str | None = None
    notes: str | None = None

class SaleInput(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)
    unit_price: float = Field(gt=0)
    customer_id: int | None = None
    sold_at: datetime = Field(default_factory=datetime.utcnow)

class PaymentInput(BaseModel):
    amount: float = Field(gt=0)

class AdvisorInput(BaseModel):
    question: str = Field(min_length=2, max_length=500)

class LoginInput(BaseModel):
    email: str
    password: str = Field(min_length=8)

class RegisterInput(LoginInput):
    name: str = Field(min_length=2, max_length=120)
    business_name: str = Field(min_length=2, max_length=160)

class PasswordResetInput(BaseModel):
    email: str
