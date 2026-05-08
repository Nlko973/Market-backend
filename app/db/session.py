import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.core.config import settings


isSqlite = settings.databaseUrl.startswith("sqlite")
if isSqlite:
    os.makedirs("data", exist_ok=True)

engine = create_engine(
    settings.databaseUrl,
    connect_args={"check_same_thread": False} if isSqlite else {},
    pool_pre_ping=True,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def getDb():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
