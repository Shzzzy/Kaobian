"""智能教练接口：统一对话入口、消息持久化、当日规划、学习历程。

设计：
- /coach/chat 是唯一对话入口，自动识别意图（规划 / 汇报 / 提问）。
- 所有对话消息落库（coach_message），切换页面或重启后不丢失。
- 无 Key 时用本地引擎完成规划、汇报落库与答疑；有 Key 时叠加真 AI 解读。
- 计划调整提案、变更历史复用 /ai 接口（右侧面板展示）。
"""
from __future__ import annotations

from datetime import date as date_type, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.config import settings
from app.ai.client import AIClient
from app.services import coach as engine

router = APIRouter(prefix="/coach", tags=["智能教练"])


class ReportIn(BaseModel):
    text: str
    date: Optional[date_type] = None


class PlanIn(BaseModel):
    date: Optional[date_type] = None
    available_hours: Optional[float] = None


class ApplyPlanIn(BaseModel):
    date: date_type
    blocks: list[dict]
    message_id: Optional[int] = None


class ParseIn(BaseModel):
    text: str


class ChatIn(BaseModel):
    text: str
    date: Optional[date_type] = None
    available_hours: Optional[float] = None


def _ai_insight(prompt: str) -> str | None:
    """有 Key 时调用真 AI 生成简短解读；无 Key 或失败返回 None。"""
    if not settings.AI_API_KEY:
        return None
    try:
        result = AIClient().chat(prompt)
        return result.reply
    except Exception:
        return None


@router.post("/parse")
def parse(payload: ParseIn, db: Session = Depends(get_db)):
    """仅解析，不落库。用于前端实时预览解析结果。"""
    parsed = engine.parse_report(payload.text)
    return {"parsed": {k: (str(v) if isinstance(v, date_type) else v)
                       for k, v in parsed.items()},
            "summary": engine.parse_report_summary(parsed)}


@router.post("/report")
def report(payload: ReportIn, db: Session = Depends(get_db)):
    """汇报学习：解析 → 落库（记录+掌握度+补强）→ 可选 AI 解读。"""
    parsed = engine.parse_report(payload.text, payload.date)
    result = engine.apply_report(db, parsed)

    ai = _ai_insight(
        "你是备考教练。基于以下真实学习汇报，用2-3句给出具体、可执行的点评和明日重点，"
        "不要臆造数据。汇报：" + result["summary"]
    )
    result["ai_insight"] = ai
    result["ai_enabled"] = bool(settings.AI_API_KEY)
    return result


@router.post("/plan")
def plan(payload: PlanIn, db: Session = Depends(get_db)):
    """基于进度生成当日计划草案（不落库）。"""
    on = payload.date or date_type.today()
    result = engine.build_smart_plan(db, on, payload.available_hours)

    ai = _ai_insight(
        "你是备考教练。基于以下真实的当日学习安排依据，用2-3句说明为什么这样安排、"
        "以及执行要点，简洁具体。依据：" + "；".join(result["reasons"])
    )
    result["ai_insight"] = ai
    result["ai_enabled"] = bool(settings.AI_API_KEY)
    return result


@router.post("/plan/apply")
def apply_plan(payload: ApplyPlanIn, db: Session = Depends(get_db)):
    """用户确认后把计划块写入任务表。"""
    n = engine.apply_plan(db, payload.date, payload.blocks)
    if payload.message_id:
        engine.mark_plan_applied(db, payload.message_id)
    return {"applied": n, "date": str(payload.date)}


# ---------------------------------------------------------------------------
# 统一对话入口
# ---------------------------------------------------------------------------
@router.post("/chat")
def chat(payload: ChatIn, db: Session = Depends(get_db)):
    """统一对话入口：自动识别意图，落库消息，返回结构化回复。

    返回 kind: plan / report / text，前端据此渲染不同卡片。
    """
    text = (payload.text or "").strip()
    if not text:
        raise HTTPException(400, "内容不能为空")

    on = payload.date or date_type.today()
    # 明天/后天规划
    if "明天" in text:
        on = on + timedelta(days=1)
    elif "后天" in text:
        on = on + timedelta(days=2)

    user_msg = engine.save_message(db, "user", "text", text)

    intent = engine.detect_intent(text)
    ai_enabled = bool(settings.AI_API_KEY)

    if intent == "plan":
        plan_result = engine.build_smart_plan(db, on, payload.available_hours)
        ai = _ai_insight(
            "你是备考教练。基于以下真实的当日学习安排依据，用2-3句说明为什么这样安排、"
            "以及执行要点，简洁具体。依据：" + "；".join(plan_result["reasons"])
        )
        plan_result["ai_insight"] = ai
        content = f"已按你的可用时间生成 {plan_result['date']} 的学习安排"
        bot = engine.save_message(db, "assistant", "plan", content, plan_result)
        kind = "plan"

    elif intent == "report":
        parsed = engine.parse_report(text, on)
        result = engine.apply_report(db, parsed)
        ai = _ai_insight(
            "你是备考教练。基于以下真实学习汇报，用2-3句给出具体、可执行的点评和明日重点，"
            "不要臆造数据。汇报：" + result["summary"]
        )
        result["ai_insight"] = ai
        result["ai_enabled"] = ai_enabled
        content = result["summary"]
        bot = engine.save_message(db, "assistant", "report", content, result)
        kind = "report"

    else:
        reply = engine.answer_question(db, text, on)
        # 有 Key 时让真 AI 补充更自然的分析（本地回答作为事实基础）
        ai = _ai_insight(
            "你是备考教练。用户的真实数据摘要如下，请用2-4句给出具体、可执行的建议，"
            "不要臆造数据。\n用户问题：" + text + "\n数据：" + reply
        )
        if ai:
            reply = reply + "\n\n💡 AI 补充：\n" + ai
        bot = engine.save_message(db, "assistant", "text", reply, {"ai_used": bool(ai)})
        kind = "text"

    return {
        "intent": intent,
        "kind": kind,
        "ai_enabled": ai_enabled,
        "user_message": {
            "id": user_msg.id, "role": "user", "kind": "text",
            "content": user_msg.content, "payload": {},
        },
        "assistant_message": {
            "id": bot.id, "role": "assistant", "kind": bot.kind,
            "content": bot.content, "payload": bot.payload or {},
        },
    }


@router.get("/messages")
def messages(limit: int = 60, db: Session = Depends(get_db)):
    """读取历史对话（切换页面后恢复用）。"""
    return {"messages": engine.list_messages(db, limit),
            "ai_enabled": bool(settings.AI_API_KEY)}


@router.delete("/messages")
def clear_messages(db: Session = Depends(get_db)):
    """清空对话记录。"""
    n = engine.clear_messages(db)
    return {"cleared": n}


@router.get("/journey")
def journey(limit: int = 40, db: Session = Depends(get_db)):
    """学习历程聚合。"""
    return engine.learning_journey(db, limit)


@router.get("/quick")
def quick(db: Session = Depends(get_db)):
    """打开即用的快速问答数据：今日计划摘要 + 待办。"""
    on = date_type.today()
    p = engine.build_smart_plan(db, on)
    return {
        "date": str(on),
        "phase": p["phase"],
        "available_hours": p["available_hours"],
        "suggested": [{"title": b["title"], "module": b["module"],
                       "minutes": b["minutes"], "tag": b["tag"]} for b in p["blocks"]],
        "reasons": p["reasons"],
        "due_count": p["due_count"],
    }
