"""教练对话消息：把教练对话持久化，切换页面/重启后不丢失。

kind 决定前端如何渲染：
- text   普通文本回复
- plan   当日规划卡片（含 blocks / reasons / applied 状态）
- report 汇报解析结果卡片（含 records / mastery_changes / boosters）
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import String, Integer, DateTime, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin


class CoachMessage(Base, TimestampMixin):
    __tablename__ = "coach_message"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # user / assistant
    kind: Mapped[str] = mapped_column(String(20), default="text", nullable=False)
    content: Mapped[str] = mapped_column(Text, default="", nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at_local: Mapped[datetime | None] = mapped_column(DateTime)
