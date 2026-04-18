import os
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# 環境変数 DATABASE_URL があればそれを使い、なければ SQLite（ローカル開発用）
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./recommendtube.db")

# Render が提供する Postgres URL は "postgres://" で始まるが、
# SQLAlchemy 2.0 は "postgresql://" が必要なので変換する
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# SQLite は同一スレッドからのみ接続可能という制約があるため無効化する
# Postgres ではこの設定は不要なので分岐する
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
