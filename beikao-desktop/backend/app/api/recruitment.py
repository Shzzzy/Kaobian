"""官方招考入口与职位表导入接口。"""
from __future__ import annotations

import csv
import io
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from openpyxl import load_workbook
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.recruitment import RecruitmentPosition

router = APIRouter(prefix="/recruitment", tags=["招考与岗位"])

# 这里只保存经人工核对的官方入口，不让模型自动猜测网址。
OFFICIAL_SOURCES = [
    {"name": "国家公务员局", "url": "https://www.scs.gov.cn/", "category": "国考", "note": "公告、大纲与重要通知"},
    {"name": "国考录用专题", "url": "http://bm.scs.gov.cn/pp/gkweb/core/web/ui/business/home/gkhome.html", "category": "国考", "note": "职位表、报名、资格审查"},
    {"name": "福建省公务员考试录用网", "url": "https://gwykl.fujian.gov.cn/Portal/", "category": "省考", "note": "福建省考公告、职位表与报名"},
    {"name": "福建省人事考试网", "url": "https://www.fjpta.com/portal/", "category": "事业单位", "note": "考试通知、计划与成绩信息"},
    {"name": "厦门市人力资源和社会保障局", "url": "https://hrss.xm.gov.cn/", "category": "事业单位", "note": "厦门事业单位招聘公告"},
    {"name": "厦门市事业单位招聘考试管理系统", "url": "https://app.hrss.xm.gov.cn/syzp/v3/", "category": "事业单位", "note": "招聘报名与考试信息"},
]

HEADER_ALIASES = {
    "position_code": ["岗位代码", "职位代码", "岗位编号", "职位编号"],
    "position_name": ["岗位名称", "职位名称", "招聘岗位", "岗位"],
    "unit_name": ["招聘单位", "单位名称", "招录机关", "主管部门"],
    "region": ["地区", "工作地点", "所在地区"],
    "recruit_count": ["招聘人数", "招录人数", "计划人数"],
    "education": ["学历", "学历要求"],
    "major": ["专业", "专业要求"],
    "political_status": ["政治面貌"],
    "experience": ["基层工作经历", "基层经历", "工作经历"],
    "requirements": ["其他条件", "其他要求", "备注", "职位简介"],
}


def _pick(row: dict, field: str) -> str:
    for alias in HEADER_ALIASES[field]:
        for key, value in row.items():
            if str(key).strip() == alias and value is not None:
                return str(value).strip()
    return ""


def _read_rows(filename: str, content: bytes) -> list[dict]:
    suffix = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if suffix == "csv":
        text = content.decode("utf-8-sig", errors="replace")
        return list(csv.DictReader(io.StringIO(text)))
    if suffix in {"xlsx", "xlsm"}:
        workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        sheet = workbook.active
        values = list(sheet.iter_rows(values_only=True))
        if not values:
            return []
        headers = [str(cell).strip() if cell is not None else "" for cell in values[0]]
        return [dict(zip(headers, row)) for row in values[1:] if any(cell is not None for cell in row)]
    raise HTTPException(400, "仅支持 .xlsx、.xlsm 或 .csv 职位表")


@router.get("/sources")
def list_official_sources():
    return OFFICIAL_SOURCES


@router.get("/positions")
def list_positions(db: Session = Depends(get_db)):
    rows = db.scalars(select(RecruitmentPosition).order_by(RecruitmentPosition.id.desc()).limit(2000)).all()
    return [
        {
            "id": x.id, "exam_name": x.exam_name, "region": x.region,
            "unit_name": x.unit_name, "position_name": x.position_name,
            "position_code": x.position_code, "recruit_count": x.recruit_count,
            "education": x.education, "major": x.major,
            "political_status": x.political_status, "experience": x.experience,
            "requirements": x.requirements, "source_name": x.source_name,
            "source_url": x.source_url, "verified_at": x.verified_at.isoformat(),
        }
        for x in rows
    ]


@router.post("/import")
async def import_positions(
    file: UploadFile = File(...),
    exam_name: str = Form(""),
    source_url: str = Form(""),
    replace_exam: bool = Form(False),
    db: Session = Depends(get_db),
):
    """导入官方职位表；不根据截图或聊天内容编造岗位。"""
    content = await file.read()
    if len(content) > 20 * 1024 * 1024:
        raise HTTPException(413, "职位表文件不能超过 20MB")
    rows = _read_rows(file.filename or "positions.csv", content)
    mapped: list[RecruitmentPosition] = []
    for row in rows:
        code = _pick(row, "position_code")
        name = _pick(row, "position_name")
        if not code and not name:
            continue
        try:
            count = int(float(_pick(row, "recruit_count") or 1))
        except ValueError:
            count = 1
        mapped.append(RecruitmentPosition(
            exam_name=exam_name.strip(), region=_pick(row, "region"),
            unit_name=_pick(row, "unit_name"), position_name=name or "未命名岗位",
            position_code=code, recruit_count=max(1, count),
            education=_pick(row, "education"), major=_pick(row, "major"),
            political_status=_pick(row, "political_status"),
            experience=_pick(row, "experience"), requirements=_pick(row, "requirements"),
            source_name=f"{exam_name or '招考'}官方职位表", source_url=source_url.strip(),
            source_file=file.filename or "", verified_at=datetime.now(),
        ))
    if not mapped:
        raise HTTPException(400, "没有识别到岗位记录，请确认表头包含岗位代码、岗位名称、招聘单位等字段")
    if replace_exam and exam_name.strip():
        db.execute(delete(RecruitmentPosition).where(RecruitmentPosition.exam_name == exam_name.strip()))
    db.add_all(mapped)
    db.commit()
    return {"imported": len(mapped), "skipped": max(0, len(rows) - len(mapped)), "exam_name": exam_name}
