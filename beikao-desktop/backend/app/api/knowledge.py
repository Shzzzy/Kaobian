"""知识点与掌握度接口。"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException

from app.core.database import get_db
from app.models import Subject, KnowledgePoint
from app.schemas import SubjectOut, KnowledgePointIn, KnowledgePointOut, MasteryUpdate
from app.services.mastery import apply_exercise

router = APIRouter(prefix="/knowledge", tags=["知识点"])


@router.get("/subjects", response_model=list[SubjectOut])
def list_subjects(db: Session = Depends(get_db)):
    return db.scalars(select(Subject).order_by(Subject.sort_order)).all()


@router.get("/points", response_model=list[KnowledgePointOut])
def list_points(subject_id: int | None = None, status: str | None = None,
                db: Session = Depends(get_db)):
    stmt = select(KnowledgePoint)
    if subject_id:
        stmt = stmt.where(KnowledgePoint.subject_id == subject_id)
    if status:
        stmt = stmt.where(KnowledgePoint.status == status)
    return db.scalars(stmt.order_by(KnowledgePoint.mastery, KnowledgePoint.id)).all()


@router.post("/points", response_model=KnowledgePointOut, status_code=201)
def create_point(payload: KnowledgePointIn, db: Session = Depends(get_db)):
    if not db.get(Subject, payload.subject_id):
        raise HTTPException(404, "科目不存在")
    p = KnowledgePoint(**payload.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@router.patch("/points/{point_id}", response_model=KnowledgePointOut)
def update_point(point_id: int, payload: dict, db: Session = Depends(get_db)):
    p = db.get(KnowledgePoint, point_id)
    if not p:
        raise HTTPException(404, "知识点不存在")
    for k, v in payload.items():
        if k in {"name", "status", "note"} and hasattr(p, k):
            setattr(p, k, v)
    db.commit()
    db.refresh(p)
    return p


@router.post("/points/{point_id}/mastery", response_model=KnowledgePointOut)
def update_mastery(point_id: int, payload: MasteryUpdate, db: Session = Depends(get_db)):
    p = db.get(KnowledgePoint, point_id)
    if not p:
        raise HTTPException(404, "知识点不存在")
    apply_exercise(db, p, payload.exercises, payload.correct,
                   evidence=payload.evidence, note=payload.note)
    db.commit()
    db.refresh(p)
    return p
