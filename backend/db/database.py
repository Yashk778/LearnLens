
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# 1. DATABASE PATH
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = PROJECT_ROOT / "learnlens.db"
DATABASE_URL = f"sqlite:///{DATABASE_PATH.as_posix()}"

# 2. DATABASE ENGINE
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)

# 3. DATABASE SESSION
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)

# 4. BASE MODEL
class Base(DeclarativeBase):
    pass

# 5. CREATE DATABASE TABLES
def init_db():
    from backend.db.models import LearnerProfileDB, LearningProgressDB

    Base.metadata.create_all(bind=engine)
