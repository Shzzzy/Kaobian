"""学习计划体系：阶段 → 计划 → 任务 → 学习记录。"""
from __future__ import annotations

from datetime import date, datetime
from sqlalchemy import String, Integer, Date, DateTime, Boolean, Text, JSON, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class StudyPhase(Base, TimestampMixin):
    __tablename__ = "study_phase"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)  # p1..p7
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    end_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    goal: Mapped[str] = mapped_column(Text, default="", nullable=False)
    knowledge_scope: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    study_method: Mapped[str] = mapped_column(Text, default="", nullable=False)
    recommended_resources: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    weekly_schedule: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    test_plan: Mapped[str] = mapped_column(Text, default="", nullable=False)
    acceptance_criteria: Mapped[str] = mapped_column(Text, default="", nullable=False)
    risk_strategy: Mapped[str] = mapped_column(Text, default="", nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    plans: Mapped[list[StudyPlan]] = relationship(back_populates="phase", cascade="all, delete-orphan")


class StudyPlan(Base, TimestampMixin):
    __tablename__ = "study_plan"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    phase_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("study_phase.id", ondelete="SET NULL"))
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    period: Mapped[str] = mapped_column(String(50), default="", nullable=False)  # 月/周 描述
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    goal: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False, index=True)
    source: Mapped[str] = mapped_column(String(20), default="user", nullable=False)  # user / ai
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    phase: Mapped[StudyPhase | None] = relationship(back_populates="plans")
    tasks: Mapped[list[StudyTask]] = relationship(back_populates="plan", cascade="all, delete-orphan")


class StudyTask(Base, TimestampMixin):
    __tablename__ = "study_task"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plan_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("study_plan.id", ondelete="SET NULL"))
    task_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    module: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    knowledge_point_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    planned_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="todo", nullable=False, index=True)  # todo/doing/done/deferred/cancelled
    tag: Mapped[str] = mapped_column(String(20), default="normal", nullable=False)  # normal/补强/追赶/复习
    is_dynamic: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)

    plan: Mapped[StudyPlan | None] = relationship(back_populates="tasks")
    records: Mapped[list[StudyRecord]] = relationship(back_populates="task", cascade="all, delete-orphan")


class StudyRecord(Base, TimestampMixin):
    __tablename__ = "study_record"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("study_task.id", ondelete="SET NULL"))
    study_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime)
    minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    module: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    source: Mapped[str] = mapped_column(String(20), default="stopwatch", nullable=False)  # stopwatch/manual/ai
    content: Mapped[str] = mapped_column(Text, default="", nullable=False)
    problems: Mapped[str] = mapped_column(Text, default="", nullable=False)   # 遇到的困难（AI 输入）
    result: Mapped[str] = mapped_column(String(20), default="", nullable=False)  # 完成度
    exercises: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    correct: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    weak_points: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    task: Mapped[StudyTask | None] = relationship(back_populates="records")
