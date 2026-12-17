"""SQLite 本地数据库：SQLAlchemy 2.0 声明式基类与会话。"""
from __future__ import annotations

from collections.abc import Generator
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker, Session

from app.core.config import settings


class Base(DeclarativeBase):
    pass


engine = create_engine(
    f"sqlite:///{settings.DB_PATH}",
    connect_args={"check_same_thread": False},
    echo=False,
    future=True,
)


@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """首次运行直接建表（开发环境）；生产用 alembic 迁移。"""
    from app import models  # noqa: F401  确保模型已注册
    Base.metadata.create_all(bind=engine)
    _upgrade_course_material_columns()


def _upgrade_course_material_columns() -> None:
    """为已安装的旧数据库补充资料获取字段，不删除原有资料。"""
    columns = {item["name"] for item in inspect(engine).get_columns("course_material")}
    additions = {
        "access_type": "VARCHAR(30) NOT NULL DEFAULT ''",
        "access_url": "TEXT NOT NULL DEFAULT ''",
        "acquisition_note": "TEXT NOT NULL DEFAULT ''",
        "applicable_exam": "VARCHAR(100) NOT NULL DEFAULT ''",
        "validity_status": "VARCHAR(30) NOT NULL DEFAULT 'unverified'",
        "verified_at": "DATE",
    }
    with engine.begin() as connection:
        for name, definition in additions.items():
            if name not in columns:
                connection.execute(text(f"ALTER TABLE course_material ADD COLUMN {name} {definition}"))
