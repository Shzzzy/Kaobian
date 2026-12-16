"""每日任务生成 + 动态规划（读取真实学习数据，生成可确认的调整建议）。"""
from __future__ import annotations

from collections import Counter
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import UserProfile, StudyRecord, StudyTask, StudyPhase, KnowledgePoint


def current_phase(db: Session, on: date) -> StudyPhase | None:
    stmt = select(StudyPhase).where(
        StudyPhase.start_date <= on, StudyPhase.end_date >= on
    ).order_by(StudyPhase.sort_order)
    return db.scalars(stmt).first()


def default_hours(profile: UserProfile | None, d: date) -> float:
    if not profile:
        return 2.0 if d.weekday() >= 5 else 1.0
    return profile.weekend_hours if d.weekday() >= 5 else profile.weekday_hours


def recent_weak_modules(db: Session, on: date, days: int = 14, top: int = 2) -> list[str]:
    """从最近学习记录的薄弱点统计高频模块。"""
    since = on - timedelta(days=days)
    records = db.scalars(
        select(StudyRecord).where(StudyRecord.study_date >= since, StudyRecord.study_date <= on)
    ).all()
    counter: Counter[str] = Counter()
    for r in records:
        if r.module:
            counter[r.module] += len(r.weak_points or []) + (1 if r.weak_points else 0)
        for w in (r.weak_points or []):
            counter[w] += 1
    # 结合低正确率的知识点
    weak_points = db.scalars(
        select(KnowledgePoint).where(KnowledgePoint.status == "薄弱知识点")
    ).all()
    for p in weak_points:
        counter[p.name] += 1
    return [name for name, _ in counter.most_common(top)]


def build_daily_tasks(db: Session, on: date, inject_weak: bool = True) -> list[dict]:
    """生成某日任务草案（不落库）。每条含 title/module/planned_minutes/tag。"""
    profile = db.scalars(select(UserProfile).limit(1)).first()
    phase = current_phase(db, on)
    hours = default_hours(profile, on)
    total_min = int(hours * 60)
    weekend = on.weekday() >= 5

    tasks: list[dict] = []
    if weekend:
        blocks = [
            ("模块专项训练（限时）", "资料分析", int(total_min * 0.35), "normal"),
            ("判断/言语限时练", "判断推理", int(total_min * 0.30), "normal"),
            ("申论小题 1 道 + 复盘", "申论小题", int(total_min * 0.35), "normal"),
        ]
    else:
        blocks = [
            ("方法课 / 限时练", "", int(total_min * 0.45), "normal"),
            ("对应练习", "", int(total_min * 0.40), "normal"),
            ("错题标注（错因+正确思路）", "", int(total_min * 0.15), "normal"),
        ]

    if phase:
        scope = phase.knowledge_scope or []
        for i, b in enumerate(blocks):
            if not b[1] and scope:
                b = (b[0], scope[i % len(scope)], b[2], b[3])
            tasks.append(dict(title=b[0], module=b[1], planned_minutes=b[2], tag=b[3]))

    if inject_weak:
        for mod in recent_weak_modules(db, on):
            tasks.append(dict(
                title=f"动态补强：{mod}", module=mod,
                planned_minutes=max(15, int(total_min * 0.15)), tag="补强",
            ))
    return tasks


def propose_adjustment(db: Session, on: date) -> dict:
    """生成计划调整提案：before/after/reason/referenced_data，不直接写入。"""
    profile = db.scalars(select(UserProfile).limit(1)).first()
    week_start = on - timedelta(days=on.weekday())
    records = db.scalars(
        select(StudyRecord).where(
            StudyRecord.study_date >= week_start, StudyRecord.study_date <= on
        )
    ).all()
    actual_min = sum(r.minutes + r.seconds // 60 for r in records)
    target_min = int((profile.weekly_target_hours if profile else 9) * 60)
    weak = recent_weak_modules(db, on)
    ratio = round(actual_min / target_min, 3) if target_min else 0.0

    before = [
        {"date": str(week_start + timedelta(days=i)), "hours": (profile.weekday_hours if i < 5 else profile.weekend_hours) if profile else (1 if i < 5 else 2)}
        for i in range(7)
    ]
    after = [dict(x) for x in before]
    # 若本周投入明显不足，把 1 天工作日任务降级为追赶（时长减半），而非无限累积
    if ratio < 0.6:
        catch = on + timedelta(days=1)
        for item in after:
            if item["date"] == str(catch):
                item["hours"] = round(item["hours"] * 0.5, 2)
                item["tag"] = "追赶"
    # 对薄弱模块插入补强块
    for mod in weak:
        after.append({"date": str(on + timedelta(days=1)), "module": mod, "minutes": 20, "tag": "补强"})

    return {
        "title": "本周计划动态调整",
        "reason": f"本周累计学习 {actual_min} 分钟，为周目标 {target_min} 分钟的 {int(ratio*100)}%；薄弱模块：{'、'.join(weak) if weak else '无'}。",
        "referenced_data": {
            "week_start": str(week_start), "actual_minutes": actual_min,
            "target_minutes": target_min, "weak_modules": weak,
            "record_count": len(records),
        },
        "before": {"days": before},
        "after": {"days": after},
    }
