"""错题本与间隔复习：基于实际表现调整复习间隔。"""
from __future__ import annotations

from datetime import date, datetime
from sqlalchemy import String, Integer, Date, DateTime, Boolean, Text, JSON, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin

ERROR_REASONS = [
    "知识点不会", "解题方法错误", "公式记忆错误", "审题错误",
    "计算错误", "时间分配不合理", "选项辨析错误", "其他原因",
]


class Mistake(Base, TimestampMixin):
    __tablename__ = "mistake"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    subject: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    module: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    knowledge_point_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    stem: Mapped[str] = mapped_column(Text, default="", nullable=False)
    options: Mapped[str] = mapped_column(Text, default="", nullable=False)
    image_path: Mapped[str] = mapped_column(String(400), default="", nullable=False)
    correct_answer: Mapped[str] = mapped_column(Text, default="", nullable=False)
    user_answer: Mapped[str] = mapped_column(Text, default="", nullable=False)
    error_reason: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    right_thinking: Mapped[str] = mapped_column(Text, default="", nullable=False)
    repeat_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    resource_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    # 间隔复习状态
    review_stage: Mapped[int] = mapped_column(Integer, default=0, nullable=False)  # 0未安排 1/2/3... 阶段
    next_review_date: Mapped[date | None] = mapped_column(Date, index=True)
    last_review_date: Mapped[date | None] = mapped_column(Date)
    mastered: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    ai_analysis: Mapped[str] = mapped_column(Text, default="", nullable=False)


class ReviewTask(Base, TimestampMixin):
    __tablename__ = "review_task"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mistake_id: Mapped[int] = mapped_column(Integer, ForeignKey("mistake.id", ondelete="CASCADE"), nullable=False, index=True)
    point_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("knowledge_point.id", ondelete="SET NULL"))
    due_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    stage: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False, index=True)  # pending/done/skipped
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime)
    result: Mapped[str] = mapped_column(String(20), default="", nullable=False)  # pass/fail
    note: Mapped[str] = mapped_column(Text, default="", nullable=False)
