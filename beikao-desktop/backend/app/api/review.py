"""错题本与间隔复习接口。"""
from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException

from app.core.database import get_db
from app.models import Mistake, ReviewTask
from app.schemas import MistakeIn, MistakeOut, ReviewResultIn
from app.services.review import create_initial_review, schedule_next, due_reviews

router = APIRouter(prefix="/review", tags=["错题与复习"])


@router.get("/mistakes", response_model=list[MistakeOut])
def list_mistakes(mastered: bool | None = None, module: str | None = None,
                  limit: int = 300, db: Session = Depends(get_db)):
    stmt = select(Mistake)
    if mastered is not None:
        stmt = stmt.where(Mistake.mastered == mastered)
    if module:
        stmt = stmt.where(Mistake.module == module)
    return db.scalars(stmt.order_by(Mistake.created_date.desc()).limit(limit)).all()


@router.post("/mistakes", response_model=MistakeOut, status_code=201)
def create_mistake(payload: MistakeIn, db: Session = Depends(get_db)):
    m = Mistake(**payload.model_dump())
    db.add(m)
    db.flush()
    create_initial_review(db, m)
    db.commit()
    db.refresh(m)
    return m


@router.patch("/mistakes/{mistake_id}", response_model=MistakeOut)
def update_mistake(mistake_id: int, payload: dict, db: Session = Depends(get_db)):
    m = db.get(Mistake, mistake_id)
    if not m:
        raise HTTPException(404, "错题不存在")
    allowed = {"stem", "options", "correct_answer", "user_answer", "error_reason",
               "right_thinking", "module", "subject", "knowledge_point_ids", "mastered"}
    for k, v in payload.items():
        if k in allowed:
            setattr(m, k, v)
    db.commit()
    db.refresh(m)
    return m


@router.delete("/mistakes/{mistake_id}", status_code=204)
def delete_mistake(mistake_id: int, db: Session = Depends(get_db)):
    m = db.get(Mistake, mistake_id)
    if not m:
        raise HTTPException(404, "错题不存在")
    db.delete(m)
    db.commit()


@router.get("/due", response_model=list[MistakeOut])
def get_due(on: date | None = None, db: Session = Depends(get_db)):
    return due_reviews(db, on or date.today())


@router.post("/review", response_model=MistakeOut)
def submit_review(payload: ReviewResultIn, db: Session = Depends(get_db)):
    m = db.get(Mistake, payload.mistake_id)
    if not m:
        raise HTTPException(404, "错题不存在")
    passed = payload.result == "pass"
    schedule_next(db, m, passed)
    if passed and m.review_stage >= 4:
        m.mastered = True
    db.commit()
    db.refresh(m)
    return m
