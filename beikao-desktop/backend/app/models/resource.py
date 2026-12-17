"""课程与学习资料管理。"""
from __future__ import annotations

from datetime import date
from sqlalchemy import String, Integer, Date, Boolean, Text, Float, JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin


class CourseMaterial(Base, TimestampMixin):
    __tablename__ = "course_material"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    material_type: Mapped[str] = mapped_column(String(50), default="课程", nullable=False)
    exam_category: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    subject: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    knowledge_points: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    source: Mapped[str] = mapped_column(String(100), default="", nullable=False)  # 官方/闲鱼/其他
    version: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    year: Mapped[int | None] = mapped_column(Integer)
    price: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_studied: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    progress: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)  # 0-100
    rating: Mapped[int | None] = mapped_column(Integer)  # 1-5
    need_update: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    purchase_date: Mapped[date | None] = mapped_column(Date)
    note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    # 学习资料的获取来源必须可追溯，未登记时不算可执行推荐。
    access_type: Mapped[str] = mapped_column(String(30), default="", nullable=False)
    access_url: Mapped[str] = mapped_column(Text, default="", nullable=False)
    acquisition_note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    applicable_exam: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    validity_status: Mapped[str] = mapped_column(String(30), default="unverified", nullable=False)
    verified_at: Mapped[date | None] = mapped_column(Date)
