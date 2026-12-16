"""知识点与掌握度：科目 → 知识点 → 掌握记录。"""
from __future__ import annotations

from datetime import date, datetime
from sqlalchemy import String, Integer, Date, DateTime, Boolean, Text, Float, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class Subject(Base, TimestampMixin):
    __tablename__ = "subject"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    category: Mapped[str] = mapped_column(String(30), default="行测", nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    knowledge_points: Mapped[list[KnowledgePoint]] = relationship(back_populates="subject", cascade="all, delete-orphan")


class KnowledgePoint(Base, TimestampMixin):
    __tablename__ = "knowledge_point"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    subject_id: Mapped[int] = mapped_column(Integer, ForeignKey("subject.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="未学习", nullable=False, index=True)
    # 未学习/学习中/已完成初学/待练习/初步掌握/熟练掌握/需要复习/薄弱知识点
    resource_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    study_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    exercise_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    correct_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    accuracy: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    review_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_test_date: Mapped[date | None] = mapped_column(Date)
    last_error_reason: Mapped[str] = mapped_column(Text, default="", nullable=False)
    ai_evaluation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    mastery: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)  # 0-100

    subject: Mapped[Subject] = relationship(back_populates="knowledge_points")
    mastery_records: Mapped[list[MasteryRecord]] = relationship(back_populates="point", cascade="all, delete-orphan")


class MasteryRecord(Base, TimestampMixin):
    __tablename__ = "mastery_record"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    point_id: Mapped[int] = mapped_column(Integer, ForeignKey("knowledge_point.id", ondelete="CASCADE"), nullable=False, index=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    mastery_before: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    mastery_after: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    evidence: Mapped[str] = mapped_column(Text, default="", nullable=False)  # 依据：练习/复习/模考
    accuracy: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    note: Mapped[str] = mapped_column(Text, default="", nullable=False)

    point: Mapped[KnowledgePoint] = relationship(back_populates="mastery_records")
