"""AI 对话、计划调整提案、变更历史。"""
from __future__ import annotations

from datetime import datetime
from sqlalchemy import String, Integer, DateTime, Boolean, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin


class AIConversation(Base, TimestampMixin):
    __tablename__ = "ai_conversation"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # user / assistant / system
    content: Mapped[str] = mapped_column(Text, nullable=False)
    context_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)  # 发送给模型的上下文预览
    tools_used: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    model: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    created_at_local: Mapped[datetime | None] = mapped_column(DateTime)


class AIPlanProposal(Base, TimestampMixin):
    __tablename__ = "ai_plan_proposal"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    conversation_id: Mapped[int | None] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    reason: Mapped[str] = mapped_column(Text, default="", nullable=False)
    referenced_data: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    before: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    after: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False, index=True)  # pending/accepted/rejected
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime)


class AIPlanChangeLog(Base, TimestampMixin):
    __tablename__ = "ai_plan_change_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    proposal_id: Mapped[int | None] = mapped_column(Integer)
    change_type: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    before: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    after: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    reason: Mapped[str] = mapped_column(Text, default="", nullable=False)
    plan_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime)
    is_reverted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
