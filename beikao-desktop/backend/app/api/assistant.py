"""日终学习汇报：先生成整理预览，用户确认后再入库。"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import CoachMessage, StudyRecord, StudyTask
from app.services import coach as engine

router = APIRouter(prefix="/assistant", tags=["学习助手"])


class CheckinIn(BaseModel):
    date: date
    status: Literal["done", "partial", "skip"]
    text: str = ""
    # 本次学习会话中每个任务累计的“实际运行秒数”，暂停时间不包含在内。
    task_seconds: dict[str, int] = {}


def build_proposal(db: Session, payload: CheckinIn) -> dict:
    tasks = db.scalars(select(StudyTask).where(StudyTask.task_date == payload.date).order_by(StudyTask.sort_order)).all()
    records = db.scalars(select(StudyRecord).where(StudyRecord.study_date == payload.date)).all()
    task_map = {t.id: t for t in tasks}
    session_records = [
        {"task_id": int(task_id), "seconds": min(24 * 3600, max(0, int(seconds)))}
        for task_id, seconds in payload.task_seconds.items()
        if int(task_id) in task_map and int(seconds) > 0
    ]
    session_seconds = sum(item["seconds"] for item in session_records)
    session_minutes = session_seconds // 60
    recorded_minutes = sum(r.minutes + r.seconds // 60 for r in records) + session_minutes
    recorded_exercises = sum(r.exercises for r in records)
    recorded_correct = sum(r.correct for r in records)
    parsed = engine.parse_report(payload.text, payload.date) if payload.text.strip() else {
        "date": payload.date, "text": "", "minutes": 0, "modules": [], "exercises": 0,
        "correct": 0, "wrong": 0, "weak_points": [], "difficulty": "", "status": payload.status,
    }
    parsed["status"] = payload.status
    extra_minutes = max(0, parsed["minutes"] - recorded_minutes)
    add_exercises = parsed["exercises"] if recorded_exercises == 0 else 0
    add_correct = parsed["correct"] if recorded_exercises == 0 else 0
    unfinished = [t for t in tasks if t.status != "done"]
    labels = {"done": "按计划完成", "partial": "部分完成", "skip": "今天没有完成"}
    return {
        "date": payload.date, "status": payload.status, "status_label": labels[payload.status],
        "planned_count": len(tasks), "done_count": sum(t.status == "done" for t in tasks),
        "recorded_minutes": recorded_minutes, "session_seconds": session_seconds,
        "session_minutes": session_minutes, "recorded_exercises": recorded_exercises,
        "parsed": parsed, "proposal": {
            "complete_remaining_tasks": payload.status == "done",
            "remaining_task_ids": [t.id for t in unfinished] if payload.status == "done" else [],
            "extra_minutes": extra_minutes, "add_exercises": add_exercises, "add_correct": add_correct,
            "weak_points": parsed["weak_points"], "modules": parsed["modules"],
            "session_records": session_records,
        },
        "summary": f"{labels[payload.status]}：计划 {len(tasks)} 项，已完成 {sum(t.status == 'done' for t in tasks)} 项；秒表已记录 {recorded_minutes} 分钟"
                   + (f"；本次秒表会话 {session_seconds // 60} 分 {session_seconds % 60} 秒（尚未入库）" if session_seconds else "")
                   + (f"；汇报补充 {extra_minutes} 分钟" if extra_minutes else "")
                   + (f"；练习题 {add_exercises} 道，正确 {add_correct} 道" if add_exercises else ""),
    }


@router.post("/checkin/preview")
def preview_checkin(payload: CheckinIn, db: Session = Depends(get_db)):
    return build_proposal(db, payload)


@router.post("/checkin/confirm")
def confirm_checkin(payload: CheckinIn, db: Session = Depends(get_db)):
    proposal = build_proposal(db, payload)
    p = proposal["proposal"]
    # 到用户明确确认后才把整日学习会话拆存为每个任务的学习记录。
    for item in p["session_records"]:
        task = db.get(StudyTask, item["task_id"])
        if not task:
            continue
        sec = item["seconds"]
        db.add(StudyRecord(
            task_id=task.id, study_date=payload.date, minutes=sec // 60, seconds=sec % 60,
            module=task.module, source="stopwatch", content=task.title,
            result="完成" if payload.status == "done" else "部分完成",
        ))
    db.flush()
    if p["complete_remaining_tasks"]:
        for task in db.scalars(select(StudyTask).where(StudyTask.id.in_(p["remaining_task_ids"]))).all():
            task.status = "done"
            from datetime import datetime
            task.completed_at = datetime.now()
    if p["extra_minutes"] > 0 or p["add_exercises"] > 0:
        parsed = dict(proposal["parsed"])
        parsed["minutes"] = p["extra_minutes"]
        parsed["exercises"] = p["add_exercises"]
        parsed["correct"] = p["add_correct"]
        engine.apply_report(db, parsed)
    else:
        db.add(CoachMessage(role="user", kind="text", content=proposal["summary"], payload={"date": str(payload.date)}))
        db.add(CoachMessage(role="assistant", kind="text", content="已整理并保存今天的学习结果。", payload={"status": payload.status}))
        db.commit()
    next_date = payload.date + timedelta(days=1)
    return {"saved": True, "summary": proposal["summary"], "next_plan_date": next_date}
