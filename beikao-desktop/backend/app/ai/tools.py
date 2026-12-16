"""AI 工具调用注册表：AI 只能通过工具访问本地数据，不直接操作数据库。"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    StudyTask, StudyRecord, Mistake, KnowledgePoint, StudyPhase, CourseMaterial,
)


def _task_to_dict(t: StudyTask) -> dict:
    return {
        "id": t.id, "date": str(t.task_date), "title": t.title,
        "module": t.module, "planned_minutes": t.planned_minutes,
        "status": t.status, "tag": t.tag,
    }


def _record_to_dict(r: StudyRecord) -> dict:
    return {
        "date": str(r.study_date), "minutes": r.minutes, "seconds": r.seconds,
        "module": r.module, "content": r.content, "problems": r.problems,
        "exercises": r.exercises, "correct": r.correct, "weak_points": r.weak_points,
    }


TOOLS: dict[str, dict] = {
    "get_today_tasks": {
        "description": "查询指定日期的学习任务列表，默认今天",
        "parameters": {"type": "object", "properties": {
            "date": {"type": "string", "description": "YYYY-MM-DD，默认今天"}}},
    },
    "get_study_records": {
        "description": "查询最近 N 天的真实学习记录",
        "parameters": {"type": "object", "properties": {
            "days": {"type": "integer", "description": "最近多少天，默认7"}}},
    },
    "get_weak_knowledge": {
        "description": "查询当前薄弱知识点与掌握度",
        "parameters": {"type": "object", "properties": {}},
    },
    "get_mistakes": {
        "description": "查询待复习错题，默认最多20条",
        "parameters": {"type": "object", "properties": {
            "limit": {"type": "integer"}}},
    },
    "get_current_phase": {
        "description": "查询当前备考阶段目标与学习方法",
        "parameters": {"type": "object", "properties": {}},
    },
    "get_materials": {
        "description": "查询课程与资料清单及预算使用情况",
        "parameters": {"type": "object", "properties": {}},
    },
    "create_task": {
        "description": "为用户创建学习任务。规划当日安排时使用；重要计划调整建议先说明再写入。",
        "parameters": {"type": "object", "properties": {
            "date": {"type": "string", "description": "YYYY-MM-DD"},
            "title": {"type": "string"},
            "module": {"type": "string"},
            "minutes": {"type": "integer", "description": "计划分钟数"},
            "tag": {"type": "string", "description": "normal/补强/追赶，默认normal"},
        }, "required": ["date", "title"]},
    },
    "log_study": {
        "description": "记录一次真实学习（用户汇报后调用）。会写入学习记录并关联任务。",
        "parameters": {"type": "object", "properties": {
            "date": {"type": "string"},
            "minutes": {"type": "integer"},
            "module": {"type": "string"},
            "content": {"type": "string", "description": "学习内容与困难"},
            "exercises": {"type": "integer"},
            "correct": {"type": "integer"},
        }, "required": ["date", "minutes"]},
    },
}


def _exec_get_today_tasks(db: Session, args: dict) -> dict:
    d = date.fromisoformat(args.get("date") or date.today().isoformat())
    items = db.scalars(select(StudyTask).where(StudyTask.task_date == d).order_by(StudyTask.sort_order)).all()
    return {"tasks": [_task_to_dict(t) for t in items]}


def _exec_get_study_records(db: Session, args: dict) -> dict:
    days = int(args.get("days") or 7)
    since = date.today() - timedelta(days=days)
    items = db.scalars(select(StudyRecord).where(StudyRecord.study_date >= since).order_by(StudyRecord.study_date)).all()
    return {"records": [_record_to_dict(r) for r in items]}


def _exec_get_weak_knowledge(db: Session, args: dict) -> dict:
    items = db.scalars(
        select(KnowledgePoint).where(KnowledgePoint.status.in_(["薄弱知识点", "待练习"]))
        .order_by(KnowledgePoint.mastery)
    ).all()
    return {"points": [
        {"id": p.id, "name": p.name, "mastery": p.mastery, "status": p.status,
         "accuracy": p.accuracy, "last_error": p.last_error_reason}
        for p in items
    ]}


def _exec_get_mistakes(db: Session, args: dict) -> dict:
    limit = int(args.get("limit") or 20)
    items = db.scalars(
        select(Mistake).where(Mistake.mastered.is_(False)).order_by(Mistake.created_date.desc()).limit(limit)
    ).all()
    return {"mistakes": [
        {"id": m.id, "module": m.module, "stem": m.stem[:200],
         "error_reason": m.error_reason, "next_review": str(m.next_review_date)}
        for m in items
    ]}


def _exec_get_current_phase(db: Session, args: dict) -> dict:
    today = date.today()
    items = db.scalars(
        select(StudyPhase).where(StudyPhase.start_date <= today, StudyPhase.end_date >= today)
    ).all()
    return {"phases": [
        {"name": p.name, "goal": p.goal, "method": p.study_method,
         "acceptance": p.acceptance_criteria, "risk": p.risk_strategy}
        for p in items
    ]}


def _exec_get_materials(db: Session, args: dict) -> dict:
    items = db.scalars(select(CourseMaterial).order_by(CourseMaterial.id)).all()
    return {"materials": [
        {"name": m.name, "type": m.material_type, "price": m.price,
         "progress": m.progress, "need_update": m.need_update}
        for m in items
    ], "total_spent": round(sum(m.price for m in items), 2)}


def _exec_create_task(db: Session, args: dict) -> dict:
    from datetime import datetime
    d = date.fromisoformat(args.get("date") or date.today().isoformat())
    t = StudyTask(
        task_date=d, title=args.get("title", "学习任务"),
        module=args.get("module", ""), planned_minutes=int(args.get("minutes") or 30),
        tag=args.get("tag", "normal"), is_dynamic=(args.get("tag") in ("补强", "追赶")),
    )
    db.add(t); db.commit(); db.refresh(t)
    return {"created": True, "id": t.id, "date": str(t.task_date), "title": t.title}


def _exec_log_study(db: Session, args: dict) -> dict:
    d = date.fromisoformat(args.get("date") or date.today().isoformat())
    r = StudyRecord(
        study_date=d, minutes=int(args.get("minutes") or 0),
        module=args.get("module", ""), source="ai_report",
        content=args.get("content", ""),
        exercises=int(args.get("exercises") or 0),
        correct=int(args.get("correct") or 0),
    )
    db.add(r); db.commit(); db.refresh(r)
    return {"logged": True, "id": r.id, "date": str(r.study_date), "minutes": r.minutes}


EXECUTORS: dict[str, Callable[[Session, dict], dict]] = {
    "get_today_tasks": _exec_get_today_tasks,
    "get_study_records": _exec_get_study_records,
    "get_weak_knowledge": _exec_get_weak_knowledge,
    "get_mistakes": _exec_get_mistakes,
    "get_current_phase": _exec_get_current_phase,
    "get_materials": _exec_get_materials,
    "create_task": _exec_create_task,
    "log_study": _exec_log_study,
}


def openai_tools_schema() -> list[dict]:
    out = []
    for name, spec in TOOLS.items():
        out.append({
            "type": "function",
            "function": {
                "name": name,
                "description": spec["description"],
                "parameters": spec["parameters"],
            },
        })
    return out


def execute_tool(db: Session, name: str, args: dict) -> dict:
    fn = EXECUTORS.get(name)
    if not fn:
        return {"error": f"未知工具: {name}"}
    return fn(db, args or {})
