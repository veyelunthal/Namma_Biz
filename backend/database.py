import os
import sqlite3
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./namma_biz.db")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase):
    pass


def _ensure_sqlite_schema() -> None:
    if not DATABASE_URL.startswith("sqlite"):
        return

    db_path = DATABASE_URL.replace("sqlite:///./", "")
    if db_path.startswith("sqlite:///"):
        db_path = db_path[len("sqlite:///"):]
    if not os.path.isabs(db_path):
        db_path = os.path.abspath(db_path)

    if not os.path.exists(db_path):
        return

    with sqlite3.connect(db_path) as conn:
        columns = {row[1] for row in conn.execute("PRAGMA table_info(users)")}
        if "business_name" not in columns:
            conn.execute("ALTER TABLE users ADD COLUMN business_name VARCHAR(160)")
        if "preferred_language" not in columns:
            conn.execute("ALTER TABLE users ADD COLUMN preferred_language VARCHAR(20) DEFAULT 'en'")
        if "reset_token" not in columns:
            conn.execute("ALTER TABLE users ADD COLUMN reset_token VARCHAR(128)")
        if "created_at" not in columns:
            conn.execute("ALTER TABLE users ADD COLUMN created_at DATETIME")
        conn.commit()


_ensure_sqlite_schema()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
