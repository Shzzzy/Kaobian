"""课程与资料管理接口。"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException

from app.core.database import get_db
from app.models import CourseMaterial
from app.schemas import MaterialIn, MaterialOut

router = APIRouter(prefix="/resources", tags=["资料"])


@router.get("", response_model=list[MaterialOut])
def list_materials(db: Session = Depends(get_db)):
    return db.scalars(select(CourseMaterial).order_by(CourseMaterial.id)).all()


@router.post("", response_model=MaterialOut, status_code=201)
def create_material(payload: MaterialIn, db: Session = Depends(get_db)):
    m = CourseMaterial(**payload.model_dump())
    db.add(m)
    db.commit()
    db.refresh(m)
    return m


@router.patch("/{material_id}", response_model=MaterialOut)
def update_material(material_id: int, payload: dict, db: Session = Depends(get_db)):
    m = db.get(CourseMaterial, material_id)
    if not m:
        raise HTTPException(404, "资料不存在")
    for k, v in payload.items():
        if hasattr(m, k) and k not in {"id", "created_at", "updated_at"}:
            setattr(m, k, v)
    db.commit()
    db.refresh(m)
    return m


@router.delete("/{material_id}", status_code=204)
def delete_material(material_id: int, db: Session = Depends(get_db)):
    m = db.get(CourseMaterial, material_id)
    if not m:
        raise HTTPException(404, "资料不存在")
    db.delete(m)
    db.commit()
