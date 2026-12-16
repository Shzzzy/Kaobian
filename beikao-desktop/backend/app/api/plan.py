"""阶段、计划、任务接口 + 驾驶舱聚合数据。"""
from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import select, func
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.database import get_db
from app.models import StudyPhase, StudyPlan, StudyTask, StudyRecord, Mistake, KnowledgePoint
from app.schemas import PhaseOut, PhaseIn, PlanIn, PlanOut, TaskIn, TaskOut, TaskPatch
from app.services.planner import build_daily_tasks, current_phase, recent_weak_modules

router = APIRouter(prefix="/plan", tags=["计划"])


@router.get("/phases", response_model=list[PhaseOut])
def list_phases(db: Session = Depends(get_db)):
    return db.scalars(select(StudyPhase).order_by(StudyPhase.sort_order)).all()


@router.post("/phases", response_model=PhaseOut, status_code=201)
def create_phase(payload: PhaseIn, db: Session = Depends(get_db)):
    p = StudyPhase(**payload.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@router.get("/current-phase", response_model=PhaseOut | None)
def get_current_phase(on: date | None = None, db: Session = Depends(get_db)):
    return current_phase(db, on or date.today())


@router.get("/plans", response_model=list[PlanOut])
def list_plans(status: str | None = None, db: Session = Depends(get_db)):
    stmt = select(StudyPlan)
    if status:
        stmt = stmt.where(StudyPlan.status == status)
    return db.scalars(stmt.order_by(StudyPlan.id)).all()


@router.post("/plans", response_model=PlanOut, status_code=201)
def create_plan(payload: PlanIn, db: Session = Depends(get_db)):
    p = StudyPlan(**payload.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@router.get("/tasks", response_model=list[TaskOut])
def list_tasks(start: date | None = None, end: date | None = None,
               status: str | None = None, db: Session = Depends(get_db)):
    stmt = select(StudyTask)
    if start:
        stmt = stmt.where(StudyTask.task_date >= start)
    if end:
        stmt = stmt.where(StudyTask.task_date <= end)
    if status:
        stmt = stmt.where(StudyTask.status == status)
    return db.scalars(stmt.order_by(StudyTask.task_date, StudyTask.sort_order)).all()


@router.post("/tasks", response_model=TaskOut, status_code=201)
def create_task(payload: TaskIn, db: Session = Depends(get_db)):
    t = StudyTask(**payload.model_dump())
    db.add(t)
    db.commit()
    db.refresh(t)
    return t


@router.patch("/tasks/{task_id}", response_model=TaskOut)
def patch_task(task_id: int, payload: TaskPatch, db: Session = Depends(get_db)):
    t = db.get(StudyTask, task_id)
    if not t:
        raise HTTPException(404, "任务不存在")
    for k, v in payload.model_dump(exclude_none=True).items():
        setattr(t, k, v)
    db.commit()
    db.refresh(t)
    return t


@router.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    t = db.get(StudyTask, task_id)
    if not t:
        raise HTTPException(404, "任务不存在")
    db.delete(t)
    db.commit()


@router.post("/tasks/generate", response_model=list[TaskOut])
def generate_tasks(on: date, persist: bool = False, db: Session = Depends(get_db)):
    """按日期规则生成任务草案；persist=true 才落库（用户确认后）。"""
    drafts = build_daily_tasks(db, on)
    if not persist:
        # 返回草案用临时对象（不入库）
        return [TaskOut(
            id=0, plan_id=None, task_date=on, title=d["title"], module=d["module"],
            knowledge_point_ids=[], planned_minutes=d["planned_minutes"],
            sort_order=i, status="todo", tag=d["tag"], is_dynamic=(d["tag"] == "补强"),
            note="草案（未保存）", completed_at=None,
        ) for i, d in enumerate(drafts)]
    created = []
    for i, d in enumerate(drafts):
        t = StudyTask(
            task_date=on, title=d["title"], module=d["module"],
            planned_minutes=d["planned_minutes"], sort_order=i,
            tag=d["tag"], is_dynamic=(d["tag"] == "补强"),
        )
        db.add(t)
        created.append(t)
    db.commit()
    for t in created:
        db.refresh(t)
    return created


@router.get("/dashboard")
def dashboard(on: date | None = None, db: Session = Depends(get_db)):
    """学习驾驶舱聚合：打开即知道今天学什么、进度、薄弱、待复习、最近节点。"""
    on = on or date.today()
    phase = current_phase(db, on)
    tasks = db.scalars(
        select(StudyTask).where(StudyTask.task_date == on).order_by(StudyTask.sort_order)
    ).all()
    tomorrow = db.scalars(
        select(StudyTask).where(StudyTask.task_date == on + timedelta(days=1)).order_by(StudyTask.sort_order)
    ).all()
    week_start = on - timedelta(days=on.weekday())
    records = db.scalars(
        select(StudyRecord).where(StudyRecord.study_date >= week_start, StudyRecord.study_date <= on)
    ).all()
    week_minutes = sum(r.minutes + r.seconds // 60 for r in records)
    weak = recent_weak_modules(db, on)
    due = db.scalars(
        select(Mistake).where(Mistake.mastered.is_(False), Mistake.next_review_date <= on).limit(5)
    ).all()
    weak_points = db.scalars(
        select(KnowledgePoint).where(KnowledgePoint.status == "薄弱知识点")
        .order_by(KnowledgePoint.mastery).limit(5)
    ).all()
    done_count = sum(1 for t in tasks if t.status == "done")

    def t_out(t: StudyTask) -> dict:
        return {"id": t.id, "title": t.title, "module": t.module,
                "planned_minutes": t.planned_minutes, "status": t.status, "tag": t.tag}

    return {
        "date": str(on),
        "phase": {"name": phase.name, "goal": phase.goal} if phase else None,
        "tasks": [t_out(t) for t in tasks],
        "tomorrow": [t_out(t) for t in tomorrow],
        "task_progress": {"done": done_count, "total": len(tasks)},
        "week_minutes": week_minutes,
        "weak_modules": weak,
        "weak_points": [{"name": p.name, "mastery": p.mastery} for p in weak_points],
        "due_reviews": [{"id": m.id, "module": m.module, "stem": m.stem[:80]} for m in due],
    }
