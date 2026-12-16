"""档案与考试目标接口。"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException

from app.core.database import get_db
from app.models import UserProfile, ExamTarget
from app.schemas import UserProfileIn, UserProfileOut, ExamTargetIn, ExamTargetOut

router = APIRouter(prefix="/profile", tags=["档案"])


@router.get("", response_model=UserProfileOut)
def get_profile(db: Session = Depends(get_db)):
    p = db.scalars(select(UserProfile).limit(1)).first()
    if not p:
        raise HTTPException(404, "档案未初始化")
    return p


@router.put("", response_model=UserProfileOut)
def update_profile(payload: UserProfileIn, db: Session = Depends(get_db)):
    p = db.scalars(select(UserProfile).limit(1)).first()
    if not p:
        p = UserProfile()
        db.add(p)
    for k, v in payload.model_dump().items():
        setattr(p, k, v)
    db.commit()
    db.refresh(p)
    return p


@router.get("/exams", response_model=list[ExamTargetOut])
def list_exams(db: Session = Depends(get_db)):
    return db.scalars(select(ExamTarget).order_by(ExamTarget.priority, ExamTarget.id)).all()


@router.post("/exams", response_model=ExamTargetOut, status_code=201)
def create_exam(payload: ExamTargetIn, db: Session = Depends(get_db)):
    e = ExamTarget(**payload.model_dump())
    db.add(e)
    db.commit()
    db.refresh(e)
    return e


@router.put("/exams/{exam_id}", response_model=ExamTargetOut)
def update_exam(exam_id: int, payload: ExamTargetIn, db: Session = Depends(get_db)):
    e = db.get(ExamTarget, exam_id)
    if not e:
        raise HTTPException(404, "考试目标不存在")
    for k, v in payload.model_dump().items():
        setattr(e, k, v)
    db.commit()
    db.refresh(e)
    return e


@router.delete("/exams/{exam_id}", status_code=204)
def delete_exam(exam_id: int, db: Session = Depends(get_db)):
    e = db.get(ExamTarget, exam_id)
    if not e:
        raise HTTPException(404, "考试目标不存在")
    db.delete(e)
    db.commit()
