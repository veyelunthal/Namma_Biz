import os
from datetime import datetime, timedelta, timezone
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session
try:
    from .database import get_db
    from .models import User
except ImportError:  # pragma: no cover - compatibility for direct script execution
    from database import get_db
    from models import User

SECRET = os.getenv("JWT_SECRET", "change-this-in-production")
ALGORITHM = "HS256"
passwords = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer = HTTPBearer()

def hash_password(password: str) -> str: return passwords.hash(password)
def verify_password(password: str, hashed: str) -> bool: return passwords.verify(password, hashed)
def issue_token(user: User) -> str:
    return jwt.encode({"sub": str(user.id), "exp": datetime.now(timezone.utc) + timedelta(days=7)}, SECRET, algorithm=ALGORITHM)
def current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer), db: Session = Depends(get_db)) -> User:
    try: user_id = int(jwt.decode(credentials.credentials, SECRET, algorithms=[ALGORITHM])["sub"])
    except (JWTError, KeyError, ValueError): raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired session")
    user = db.get(User, user_id)
    if not user: raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found")
    return user
