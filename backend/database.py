from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
import os

# SQLite — file database.db akan dibuat otomatis di root project
# Tidak perlu install apapun, langsung jalan
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR}/database.db")

# check_same_thread=False wajib untuk SQLite + FastAPI (multi-thread)
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    """Import semua models di sini supaya Base tahu semua tabel."""
    from backend.models.code import CodeApp  # noqa
    # tambah model lain di sini kalau ada
    Base.metadata.create_all(bind=engine, checkfirst=True)