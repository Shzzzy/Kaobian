"""个人备考档案与考试目标。"""
from __future__ import annotations

from datetime import date
from sqlalchemy import String, Integer, Date, Boolean, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin


class UserProfile(Base, TimestampMixin):
    __tablename__ = "user_profile"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # 基本信息
    name: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    birth_date: Mapped[date | None] = mapped_column(Date)
    region: Mapped[str] = mapped_column(String(50), default="厦门", nullable=False)
    education: Mapped[str] = mapped_column(String(50), default="全日制本科", nullable=False)
    graduate_date: Mapped[date | None] = mapped_column(Date)
    major_name: Mapped[str] = mapped_column(String(100), default="材料成型及控制工程", nullable=False)
    major_code: Mapped[str] = mapped_column(String(30), default="", nullable=False)
    major_category: Mapped[str] = mapped_column(String(50), default="机械类", nullable=False)
    political_status: Mapped[str] = mapped_column(String(30), default="非中共党员", nullable=False)
    ethnicity: Mapped[str] = mapped_column(String(30), default="汉族", nullable=False)
    # 工作与资格
    work_state: Mapped[str] = mapped_column(String(30), default="在职备考", nullable=False)
    work_units: Mapped[list] = mapped_column(JSON, default=list, nullable=False)  # [{unit,start,end,nature}]
    has_social_security: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    grassroots_years_claim: Mapped[float] = mapped_column(Integer, default=0, nullable=False)
    grassroots_verified: Mapped[str] = mapped_column(String(20), default="待核实", nullable=False)
    certificates: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    # 学习配置
    weekday_hours: Mapped[float] = mapped_column(Integer, default=1, nullable=False)
    weekend_hours: Mapped[float] = mapped_column(Integer, default=2, nullable=False)
    weekly_target_hours: Mapped[float] = mapped_column(Integer, default=9, nullable=False)
    budget_min: Mapped[float] = mapped_column(Integer, default=500, nullable=False)
    budget_max: Mapped[float] = mapped_column(Integer, default=1000, nullable=False)
    plan_start: Mapped[date | None] = mapped_column(Date)
    plan_end: Mapped[date | None] = mapped_column(Date)
    experience_level: Mapped[str] = mapped_column(String(30), default="零基础", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)


class ExamTarget(Base, TimestampMixin):
    __tablename__ = "exam_target"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)       # 如 2028 福建省考
    category: Mapped[str] = mapped_column(String(30), nullable=False)    # 事业单位 / 省考 / 国考
    priority: Mapped[int] = mapped_column(Integer, default=2, nullable=False)  # 1主攻 2次要 3辅助
    exam_date: Mapped[date | None] = mapped_column(Date)
    date_is_estimate: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    official_url: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
