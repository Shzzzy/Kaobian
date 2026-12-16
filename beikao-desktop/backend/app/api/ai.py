"""AI 助手接口：对话、计划调整提案、变更历史、撤销。"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException

from app.core.database import get_db
from app.core.config import settings
from app.models import AIConversation, AIPlanProposal, AIPlanChangeLog, StudyTask, StudyPlan
from app.schemas import ChatIn, ProposalOut, AISettingsIn, AISettingsOut
from app.ai.client import AIClient, mask_text
from app.services.planner import propose_adjustment

router = APIRouter(prefix="/ai", tags=["AI助手"])


def _client() -> AIClient:
    return AIClient()


@router.post("/chat")
def chat(payload: ChatIn, db: Session = Depends(get_db)):
    history = db.scalars(
        select(AIConversation).order_by(AIConversation.id.desc()).limit(10)
    ).all()[::-1]
    result = _client().chat(
        payload.message,
        history=[{"role": h.role, "content": h.content} for h in history],
    )
    db.add(AIConversation(
        role="user", content=payload.message,
        context_summary=result.context_preview, tools_used=[], model=result.model,
        created_at_local=datetime.now(),
    ))
    db.add(AIConversation(
        role="assistant", content=result.reply,
        context_summary=result.context_preview, tools_used=result.tools_used,
        model=result.model, created_at_local=datetime.now(),
    ))
    db.commit()
    return {
        "reply": result.reply,
        "context_preview": result.context_preview,
        "tools_used": result.tools_used,
        "model": result.model,
    }


@router.get("/history")
def history(limit: int = 40, db: Session = Depends(get_db)):
    items = db.scalars(
        select(AIConversation).order_by(AIConversation.id.desc()).limit(limit)
    ).all()[::-1]
    return [{"role": x.role, "content": x.content, "tools_used": x.tools_used,
             "created_at": x.created_at_local.isoformat() if x.created_at_local else None}
            for x in items]


@router.delete("/history", status_code=204)
def clear_history(db: Session = Depends(get_db)):
    for x in db.scalars(select(AIConversation)).all():
        db.delete(x)
    db.commit()


@router.post("/propose", response_model=ProposalOut, status_code=201)
def create_proposal(on: str | None = None, db: Session = Depends(get_db)):
    day = datetime.strptime(on, "%Y-%m-%d").date() if on else datetime.now().date()
    d = propose_adjustment(db, day)
    p = AIPlanProposal(
        title=d["title"], reason=d["reason"],
        referenced_data=d["referenced_data"], before=d["before"], after=d["after"],
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@router.get("/proposals", response_model=list[ProposalOut])
def list_proposals(status: str | None = None, db: Session = Depends(get_db)):
    stmt = select(AIPlanProposal)
    if status:
        stmt = stmt.where(AIPlanProposal.status == status)
    return db.scalars(stmt.order_by(AIPlanProposal.id.desc()).limit(50)).all()


@router.post("/proposals/{proposal_id}/accept")
def accept_proposal(proposal_id: int, db: Session = Depends(get_db)):
    """用户确认后写入正式计划，并记录变更历史（可撤销）。"""
    p = db.get(AIPlanProposal, proposal_id)
    if not p:
        raise HTTPException(404, "提案不存在")
    if p.status != "pending":
        raise HTTPException(400, "提案已处理")

    changes = []
    after = p.after or {}
    for day in after.get("days", []):
        d = datetime.strptime(day["date"], "%Y-%m-%d").date()
        if "module" in day and day.get("tag") == "补强":
            t = StudyTask(
                task_date=d, title=f"动态补强：{day['module']}",
                module=day["module"], planned_minutes=day.get("minutes", 20),
                tag="补强", is_dynamic=True,
            )
            db.add(t)
            changes.append({"type": "add_task", "task": t.title, "date": str(d)})

    plan_version = 1
    plan = db.scalars(select(StudyPlan).order_by(StudyPlan.id.desc())).first()
    if plan:
        plan.version += 1
        plan_version = plan.version

    p.status = "accepted"
    p.confirmed_at = datetime.now()
    db.add(AIPlanChangeLog(
        proposal_id=p.id, change_type="plan_adjust",
        before=p.before, after=p.after, reason=p.reason,
        plan_version=plan_version, confirmed_at=datetime.now(),
    ))
    db.commit()
    return {"accepted": True, "changes": changes, "plan_version": plan_version}


@router.post("/proposals/{proposal_id}/reject")
def reject_proposal(proposal_id: int, db: Session = Depends(get_db)):
    p = db.get(AIPlanProposal, proposal_id)
    if not p:
        raise HTTPException(404, "提案不存在")
    p.status = "rejected"
    p.confirmed_at = datetime.now()
    db.commit()
    return {"rejected": True}


@router.get("/changes")
def list_changes(db: Session = Depends(get_db)):
    items = db.scalars(
        select(AIPlanChangeLog).order_by(AIPlanChangeLog.id.desc()).limit(50)
    ).all()
    return [{"id": x.id, "change_type": x.change_type, "reason": x.reason,
             "plan_version": x.plan_version, "confirmed_at": x.confirmed_at.isoformat() if x.confirmed_at else None,
             "is_reverted": x.is_reverted} for x in items]


@router.post("/changes/{change_id}/revert")
def revert_change(change_id: int, db: Session = Depends(get_db)):
    c = db.get(AIPlanChangeLog, change_id)
    if not c:
        raise HTTPException(404, "变更记录不存在")
    if c.is_reverted:
        raise HTTPException(400, "已撤销")
    changes = c.after or {}
    reverted = 0
    for day in changes.get("days", []):
        if day.get("tag") == "补强" and "module" in day:
            d = datetime.strptime(day["date"], "%Y-%m-%d").date()
            tasks = db.scalars(
                select(StudyTask).where(StudyTask.task_date == d,
                                        StudyTask.tag == "补强",
                                        StudyTask.module == day["module"])
            ).all()
            for t in tasks:
                db.delete(t)
                reverted += 1
    c.is_reverted = True
    db.commit()
    return {"reverted": True, "tasks_removed": reverted}


@router.get("/settings", response_model=AISettingsOut)
def get_settings():
    key = settings.AI_API_KEY
    masked = (key[:6] + "…" + key[-4:]) if len(key) > 12 else ("…" if key else "")
    return AISettingsOut(
        base_url=settings.AI_BASE_URL, model=settings.AI_MODEL,
        api_key_masked=masked, temperature=settings.AI_TEMPERATURE,
        timeout=settings.AI_TIMEOUT, configured=bool(key),
        context_mask_enabled=True,
    )


@router.put("/settings")
def set_settings(payload: AISettingsIn):
    """运行时更新模型配置（不落明文到前端，仅保存在后端进程与 .env 可选）。"""
    settings.AI_BASE_URL = payload.base_url
    settings.AI_MODEL = payload.model
    if payload.api_key:
        settings.AI_API_KEY = payload.api_key
    settings.AI_TEMPERATURE = payload.temperature
    settings.AI_TIMEOUT = payload.timeout
    key = settings.AI_API_KEY
    masked = (key[:6] + "…" + key[-4:]) if len(key) > 12 else ("…" if key else "")
    return AISettingsOut(
        base_url=settings.AI_BASE_URL, model=settings.AI_MODEL,
        api_key_masked=masked, temperature=settings.AI_TEMPERATURE,
        timeout=settings.AI_TIMEOUT, configured=bool(key),
        context_mask_enabled=payload.context_mask_enabled,
    )
