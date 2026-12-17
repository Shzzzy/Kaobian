"""首次设置向导：收集备考条件、预览总方案并确认保存。"""
from __future__ import annotations

from datetime import date, timedelta

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import ExamTarget, StudyPhase, SystemConfig, UserProfile

router = APIRouter(prefix="/onboarding", tags=["首次设置"])


class ExamInput(BaseModel):
    name: str
    category: str
    exam_date: date | None = None
    date_is_estimate: bool = True
    official_url: str = ""


class OnboardingInput(BaseModel):
    plan_start: date
    plan_end: date
    weekday_hours: float = 1
    weekend_hours: float = 2
    region: str = "厦门"
    education: str = "本科"
    major_category: str = ""
    political_status: str = ""
    experience_level: str = "零基础"
    exams: list[ExamInput] = Field(default_factory=list)


def weekly_hours(payload: OnboardingInput) -> float:
    return round(payload.weekday_hours * 5 + payload.weekend_hours * 2, 1)


def build_phases(payload: OnboardingInput) -> list[dict]:
    total_days = max(4, (payload.plan_end - payload.plan_start).days + 1)
    definitions = [
        ("p1", "基础打底期", 0.35, "完成基础方法学习，建立知识框架与错题本"),
        ("p2", "强化训练期", 0.25, "分模块专项训练，提高正确率和解题速度"),
        ("p3", "补强验收期", 0.15, "针对薄弱模块补强并进行阶段测验"),
        ("p4", "冲刺模考期", 0.25, "整卷限时模考、错题复盘并调整考试策略"),
    ]
    result, cursor, used = [], payload.plan_start, 0
    for index, (code, name, ratio, goal) in enumerate(definitions):
        days = total_days - used if index == len(definitions) - 1 else max(1, round(total_days * ratio))
        end = min(payload.plan_end, cursor + timedelta(days=days - 1))
        result.append({
            "code": code, "name": name, "start_date": cursor, "end_date": end,
            "goal": goal, "knowledge_scope": ["按目标考试大纲确定学习范围和优先级"],
            "study_method": "先看范围与目标，再学方法并立即练习，最后用错题复盘",
            "recommended_resources": ["优先使用免费可靠的官方大纲、公开课程和已核对资料"],
            "weekly_schedule": {"工作日": f"每天 {payload.weekday_hours:g} 小时", "周末": f"每天 {payload.weekend_hours:g} 小时"},
            "test_plan": "阶段结束时进行小测或整卷验收",
            "acceptance_criteria": "能够独立完成本阶段核心题型，并明确下一轮补强重点",
            "risk_strategy": "执行不足时优先保复习和基础任务，不无限堆积新任务",
            "sort_order": index + 1,
        })
        used += days
        cursor = end + timedelta(days=1)
    return result


def preview_payload(payload: OnboardingInput) -> dict:
    days = (payload.plan_end - payload.plan_start).days + 1
    hours = weekly_hours(payload)
    return {
        "generator": "备考规划引擎", "plan_start": payload.plan_start, "plan_end": payload.plan_end,
        "total_days": days, "total_weeks": round(days / 7, 1), "weekly_hours": hours,
        "estimated_total_hours": round(days / 7 * hours, 1), "phases": build_phases(payload),
        "note": "方案日期由用户目标倒排；考试日期仍以官方公告为准。",
    }


def config_row(db: Session) -> SystemConfig | None:
    return db.scalar(select(SystemConfig).where(SystemConfig.key == "onboarding"))


@router.get("/status")
def status(db: Session = Depends(get_db)):
    row = config_row(db)
    return {"completed": bool(row and row.value.get("completed"))}


@router.post("/preview")
def preview(payload: OnboardingInput):
    return preview_payload(payload)


@router.post("/complete")
def complete(payload: OnboardingInput, db: Session = Depends(get_db)):
    plan = preview_payload(payload)
    profile = db.scalar(select(UserProfile).limit(1))
    if not profile:
        profile = UserProfile()
        db.add(profile)
    for key in ["plan_start", "plan_end", "weekday_hours", "weekend_hours", "region", "education", "major_category", "political_status", "experience_level"]:
        setattr(profile, key, getattr(payload, key))
    profile.weekly_target_hours = plan["weekly_hours"]

    # 用户在这里明确确认“采用方案”，因此用新方案替换默认阶段和考试目标。
    db.query(StudyPhase).delete(synchronize_session=False)
    db.query(ExamTarget).delete(synchronize_session=False)
    db.flush()
    for phase in plan["phases"]:
        db.add(StudyPhase(**phase))
    for index, exam in enumerate(payload.exams):
        db.add(ExamTarget(**exam.model_dump(), priority=1 if index == 0 else 2, enabled=True))
    row = config_row(db)
    if not row:
        row = SystemConfig(key="onboarding", description="首次设置确认状态")
        db.add(row)
    row.value = {"completed": True, "generator": plan["generator"]}
    db.commit()
    return {"completed": True, "plan": plan}
