"""学习记录与学习计时接口。"""
from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException

from app.core.database import get_db
from app.models import StudyRecord, StudyTask
from app.schemas import RecordIn, RecordOut

router = APIRouter(prefix="/records", tags=["学习记录"])


@router.get("", response_model=list[RecordOut])
def list_records(start: date | None = None, end: date | None = None,
                 limit: int = 200, db: Session = Depends(get_db)):
    stmt = select(StudyRecord)
    if start:
        stmt = stmt.where(StudyRecord.study_date >= start)
    if end:
        stmt = stmt.where(StudyRecord.study_date <= end)
    return db.scalars(stmt.order_by(StudyRecord.study_date.desc()).limit(limit)).all()


@router.post("", response_model=RecordOut, status_code=201)
def create_record(payload: RecordIn, db: Session = Depends(get_db)):
    r = StudyRecord(**payload.model_dump())
    db.add(r)
    # 若关联任务，自动标记完成
    if r.task_id:
        task = db.get(StudyTask, r.task_id)
        if task:
            from datetime import datetime
            task.status = "done"
            task.completed_at = datetime.now()
    db.commit()
    db.refresh(r)
    return r


@router.delete("/{record_id}", status_code=204)
def delete_record(record_id: int, db: Session = Depends(get_db)):
    r = db.get(StudyRecord, record_id)
    if not r:
        raise HTTPException(404, "记录不存在")
    db.delete(r)
    db.commit()
