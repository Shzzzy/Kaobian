"""招考官方入口与岗位信息模型。"""
from __future__ import annotations

from datetime import date, datetime
from sqlalchemy import String, Integer, Date, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class RecruitmentPosition(Base):
    __tablename__ = "recruitment_position"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    exam_name: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    region: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    unit_name: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    position_name: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    position_code: Mapped[str] = mapped_column(String(100), default="", nullable=False, index=True)
    recruit_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    education: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    major: Mapped[str] = mapped_column(Text, default="", nullable=False)
    political_status: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    experience: Mapped[str] = mapped_column(Text, default="", nullable=False)
    requirements: Mapped[str] = mapped_column(Text, default="", nullable=False)
    source_name: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    source_url: Mapped[str] = mapped_column(Text, default="", nullable=False)
    source_file: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    verified_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)

