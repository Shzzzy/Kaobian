"""智能教练引擎：自然语言汇报解析、基于进度的当日规划、动态补强、学习历程。

设计要点：
- 无 API Key 时依靠本地规则引擎工作（开箱即用）。
- 有 Key 时由 AI 层调用本引擎的工具，生成更自然的建议。
- 所有写入都形成可追溯的学习记录 + 掌握度更新 + 补强任务，不静默覆盖。
"""
from __future__ import annotations

import re
from collections import defaultdict
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    UserProfile, StudyPhase, StudyTask, StudyRecord,
    KnowledgePoint, Mistake, CoachMessage,
)
from app.services.mastery import apply_exercise
from app.services.planner import current_phase, default_hours, recent_weak_modules

# 已知模块（用于从自然语言中识别）
MODULES = [
    "资料分析", "判断推理", "言语理解", "数量关系", "常识判断",
    "申论小题", "申论大作文", "申论", "政治理论", "时政",
    "综合基础知识", "公基", "法律", "经济", "职测", "综应",
]

STATUS_WORDS = {
    "done": ["完成", "学完", "做完", "搞定", "结束了"],
    "partial": ["做了一部分", "没做完", "只做了", "只能学", "只学了", "中断", "卡住"],
    # "加班/太累"只是困难描述，不等于没学；明确否定词才判 skip
    "skip": ["没学", "没做", "没时间学", "完全没", "整天空", "摸鱼了", "停了"],
}


# ---------------------------------------------------------------------------
# 1) 自然语言汇报解析
# ---------------------------------------------------------------------------
def parse_report(text: str, on: date | None = None) -> dict:
    """从自然语言提取：模块、时长、做题数、正确数、薄弱点、困难、状态。"""
    t = (text or "").strip()
    on = on or date.today()
    low = t.lower()

    # --- 时长（分钟）---
    minutes = 0
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:个)?\s*(?:小时|hr|h)\b", low)
    if m:
        minutes += int(float(m.group(1)) * 60)
    else:
        m = re.search(r"半\s*(?:个)?\s*小时", t)
        if m:
            minutes += 30
    m2 = re.search(r"(\d+)\s*(?:分钟|min|分)\b", low)
    if m2:
        minutes += int(m2.group(1))

    # --- 做题数 / 正确数 / 错误数 ---
    exercises = 0
    correct = 0
    wrong = 0
    m = re.search(r"(?:做了|写了|刷了|练了)?\s*(\d+)\s*(?:道|题|个)", t)
    if m:
        exercises = int(m.group(1))
    m = re.search(r"(?:对了|正确|答对)\s*(\d+)", t)
    if m:
        correct = int(m.group(1))
    m = re.search(r"(?:错了|错)\s*(\d+)", t)
    if m:
        wrong = int(m.group(1))
    m = re.search(r"正确率\s*(\d+)\s*%", t)
    if m and exercises:
        correct = round(exercises * int(m.group(1)) / 100)
    if exercises and not correct and wrong:
        correct = max(0, exercises - wrong)
    if correct and not exercises:
        exercises = correct + wrong

    # --- 模块识别 ---
    modules = [mod for mod in MODULES if mod in t]
    if not modules:
        alias = {
            "增长": "资料分析", "比重": "资料分析", "资料": "资料分析",
            "图推": "判断推理", "逻辑": "判断推理", "判断": "判断推理",
            "言语": "言语理解", "数量": "数量关系", "常识": "常识判断",
            "概括": "申论小题", "对策": "申论小题", "作文": "申论大作文",
        }
        for k, v in alias.items():
            if k in t and v not in modules:
                modules.append(v)

    # --- 薄弱点 / 困难 ---
    weak: list[str] = []
    for kw in ["增长率", "比重", "倍数", "隔年", "混合增长", "基期", "现期"]:
        if kw in t:
            weak.append(kw)
    for mod in modules:
        if re.search(rf"{re.escape(mod)}[^。；，,\n]{{0,12}}(?:错|慢|不会|没懂|卡|薄弱|差|不熟)", t):
            if mod not in weak:
                weak.append(mod)
    if re.search(r"(?:太慢|速度慢|时间不够|来不及)", t):
        weak.append("答题速度")
    if re.search(r"(?:粗心|看错|审题)", t):
        weak.append("审题")

    # --- 困难/状态描述 ---
    difficulty = ""
    dm = re.search(r"(?:困难|问题|卡在|难点)[:：]?([^。；\n]+)", t)
    if dm:
        difficulty = dm.group(1).strip()
    elif re.search(r"(?:加班|没时间|太累|状态不好)", t):
        difficulty = "时间/状态受限"

    # --- 完成状态 ---
    status = "done"
    for w in STATUS_WORDS["skip"]:
        if w in t:
            status = "skip"; break
    if status != "skip":
        for w in STATUS_WORDS["partial"]:
            if w in t:
                status = "partial"; break

    # 若时长为 0 但提到了学习动作，给个温和默认（避免 0 记录）
    if minutes == 0 and status == "done":
        minutes = 25  # 单节默认

    return {
        "date": on,
        "text": t,
        "minutes": max(0, min(600, minutes)),
        "modules": modules,
        "exercises": exercises,
        "correct": correct,
        "wrong": wrong,
        "weak_points": list(dict.fromkeys(weak)),
        "difficulty": difficulty,
        "status": status,
    }


def parse_report_summary(parsed: dict) -> str:
    """把解析结果渲染成人类可读的摘要，用于 AI 分析输入与前端展示。"""
    mods = "、".join(parsed["modules"]) or "综合"
    weak = "、".join(parsed["weak_points"]) or "无"
    acc = f"{parsed['correct']}/{parsed['exercises']}" if parsed["exercises"] else "未记录"
    status_map = {"done": "完成", "partial": "部分完成", "skip": "未学/受限"}
    return (
        f"{parsed['date']} 学习 {mods}，时长 {parsed['minutes']} 分钟，"
        f"做题 {acc}，状态：{status_map[parsed['status']]}，"
        f"薄弱/困难：{weak}" + (f"（{parsed['difficulty']}）" if parsed["difficulty"] else "")
    )


# ---------------------------------------------------------------------------
# 2) 汇报落库：记录 + 掌握度更新 + 动态补强
# ---------------------------------------------------------------------------
def _match_knowledge_points(db: Session, names: list[str]) -> list[KnowledgePoint]:
    if not names:
        return []
    points: list[KnowledgePoint] = []
    for name in names:
        hits = db.scalars(
            select(KnowledgePoint).where(KnowledgePoint.name.contains(name)).limit(3)
        ).all()
        points.extend(hits)
    # 去重
    seen = set(); out = []
    for p in points:
        if p.id not in seen:
            seen.add(p.id); out.append(p)
    return out


def apply_report(db: Session, parsed: dict) -> dict:
    """把一次汇报写入：学习记录 + 知识点掌握度 + 后续补强任务。返回落库结果。"""
    on = parsed["date"]
    mods = parsed["modules"] or ["综合"]
    exercises = parsed["exercises"]
    correct = parsed["correct"]
    weak = parsed["weak_points"]

    # 1) 学习记录（每个模块一条，时长均分）
    per = max(1, parsed["minutes"] // len(mods))
    records = []
    for i, mod in enumerate(mods):
        mins = per if i < len(mods) - 1 else parsed["minutes"] - per * (len(mods) - 1)
        r = StudyRecord(
            study_date=on,
            minutes=max(0, mins),
            seconds=0,
            module=mod,
            source="report",
            content=parsed["text"][:500],
            problems=parsed["difficulty"],
            exercises=exercises if len(mods) == 1 else 0,
            correct=correct if len(mods) == 1 else 0,
            weak_points=weak,
        )
        db.add(r); records.append(r)

    # 2) 掌握度更新：命中知识点的按正确率更新，薄弱的标记
    kps = _match_knowledge_points(db, weak or mods)
    mastery_changes = []
    ex_each = round(exercises / len(kps)) if kps and exercises else 0
    cor_each = round(correct / len(kps)) if kps and correct else 0
    for p in kps:
        before = p.mastery
        note = "、".join(weak) if weak else parsed["difficulty"]
        apply_exercise(db, p, ex_each, cor_each, evidence="学习汇报", note=note[:200])
        if weak:
            p.status = "薄弱知识点"
        mastery_changes.append({"name": p.name, "before": before, "after": p.mastery})

    # 3) 动态补强：薄弱点安排到后续 3 天
    boosters = []
    if weak and parsed["status"] != "skip":
        weak_targets = weak[:2]
        for offset, target in enumerate(weak_targets):
            d = on + timedelta(days=offset + 1)
            t = StudyTask(
                task_date=d,
                title=f"动态补强：{target}",
                module=target,
                planned_minutes=20,
                tag="补强",
                is_dynamic=True,
                note=f"来自 {on} 学习汇报：{parse_report_summary(parsed)[:120]}",
            )
            db.add(t); boosters.append({"date": str(d), "module": target, "minutes": 20})

    # 4) 状态受限时，次日任务降级为"追赶"（不无限累积）
    catch_up = None
    if parsed["status"] == "skip":
        d = on + timedelta(days=1)
        t = StudyTask(
            task_date=d, title="追赶：降低门槛的核心任务",
            module=mods[0], planned_minutes=30, tag="追赶", is_dynamic=True,
            note="昨日未完成，按 30 分钟低门槛重启，不累积旧任务",
        )
        db.add(t); catch_up = str(d)

    db.commit()
    for r in records:
        db.refresh(r)

    return {
        "summary": parse_report_summary(parsed),
        "records": [{"id": r.id, "date": str(r.study_date), "module": r.module,
                     "minutes": r.minutes} for r in records],
        "mastery_changes": mastery_changes,
        "boosters": boosters,
        "catch_up": catch_up,
        "parsed": {k: (str(v) if isinstance(v, date) else v) for k, v in parsed.items()},
    }


# ---------------------------------------------------------------------------
# 3) 基于进度的当日规划
# ---------------------------------------------------------------------------
def build_smart_plan(
    db: Session,
    on: date | None = None,
    available_hours: float | None = None,
) -> dict:
    """根据今日可用时长 + 当前阶段 + 本周进度 + 薄弱 + 待复习错题，生成当日计划。"""
    on = on or date.today()
    profile = db.scalars(select(UserProfile).limit(1)).first()
    phase = current_phase(db, on)
    default = default_hours(profile, on)
    hours = available_hours if available_hours is not None else default
    total = max(10, int(hours * 60))

    # 本周进度
    week_start = on - timedelta(days=on.weekday())
    week_records = db.scalars(
        select(StudyRecord).where(StudyRecord.study_date >= week_start, StudyRecord.study_date <= on)
    ).all()
    week_min = sum(r.minutes + r.seconds // 60 for r in week_records)
    target_week = int((profile.weekly_target_hours if profile else 9) * 60)
    ratio = round(week_min / target_week, 3) if target_week else 0.0

    weak_mods = recent_weak_modules(db, on, top=3)
    weak_points = db.scalars(
        select(KnowledgePoint).where(KnowledgePoint.status == "薄弱知识点")
        .order_by(KnowledgePoint.mastery).limit(4)
    ).all()
    due_mistakes = db.scalars(
        select(Mistake).where(Mistake.mastered.is_(False), Mistake.next_review_date <= on)
        .limit(5)
    ).all()

    scope = phase.knowledge_scope if phase and phase.knowledge_scope else ["资料分析", "判断推理", "申论小题"]

    # ---- 按权重分配时间块 ----
    blocks: list[dict] = []
    due_min = min(20, total // 5) if due_mistakes else 0
    boost_min = min(25, total // 4) if (weak_mods or weak_points) else 0
    core_min = total - due_min - boost_min

    # 核心学习块：阶段知识点优先
    core_blocks = [
        ("方法课 / 限时训练", scope[0 % len(scope)]),
        ("对应专项练习", scope[1 % len(scope)] if len(scope) > 1 else scope[0]),
        ("错题标注（错因 + 正确思路）", "复盘"),
    ]
    weights = [0.45, 0.35, 0.20]
    for (title, mod), w in zip(core_blocks, weights):
        blocks.append({"title": title, "module": mod,
                       "minutes": max(5, int(core_min * w)), "tag": "normal", "reason": "阶段核心"})

    # 薄弱补强块
    if boost_min:
        target = weak_mods[0] if weak_mods else (weak_points[0].name if weak_points else scope[0])
        blocks.append({"title": f"薄弱补强：{target}", "module": target,
                       "minutes": boost_min, "tag": "补强",
                       "reason": f"近期薄弱：{target}"})

    # 待复习错题块
    if due_min:
        blocks.append({"title": f"复习到期错题 {len(due_mistakes)} 道", "module": "错题复盘",
                       "minutes": due_min, "tag": "normal",
                       "reason": f"{len(due_mistakes)} 道错题今日到期"})

    # 追赶降级：本周进度明显不足时，压缩任务量
    catch_note = None
    if ratio < 0.6 and week_min > 0:
        for b in blocks:
            b["minutes"] = max(5, int(b["minutes"] * 0.75))
        catch_note = f"本周已学 {week_min} 分钟（目标 {target_week} 的 {int(ratio*100)}%），今日任务量压缩 25%，优先保核心，不累积旧任务。"

    # 校验总时长不超限
    diff = sum(b["minutes"] for b in blocks) - total
    if diff > 0 and blocks:
        blocks[0]["minutes"] = max(5, blocks[0]["minutes"] - diff)

    reasons = [
        f"今日可用 {hours} 小时（{'自定义' if available_hours is not None else '默认工作日1h/周末2h'}）",
        f"当前阶段：{phase.name if phase else '未匹配'} · {phase.goal[:30] if phase else ''}",
        f"本周进度 {int(ratio*100)}%（{week_min}/{target_week} 分钟）",
        f"近期薄弱模块：{'、'.join(weak_mods) if weak_mods else '暂未发现'}",
        f"待复习错题 {len(due_mistakes)} 道",
    ]
    if catch_note:
        reasons.append(catch_note)

    return {
        "date": str(on),
        "available_hours": hours,
        "total_minutes": total,
        "phase": phase.name if phase else None,
        "blocks": blocks,
        "reasons": reasons,
        "weak_modules": weak_mods,
        "due_count": len(due_mistakes),
    }


def apply_plan(db: Session, on: date, blocks: list[dict]) -> int:
    """把确认后的计划块写入任务表（先清当日未完成的草案，不覆盖已完成）。"""
    # 删除当日未完成的旧任务（避免重复），保留已完成
    old = db.scalars(
        select(StudyTask).where(StudyTask.task_date == on, StudyTask.status == "todo")
    ).all()
    for t in old:
        db.delete(t)
    for i, b in enumerate(blocks):
        db.add(StudyTask(
            task_date=on, title=b["title"], module=b.get("module", ""),
            planned_minutes=int(b.get("minutes", 20)), tag=b.get("tag", "normal"),
            is_dynamic=(b.get("tag") == "补强"), sort_order=i,
            note=b.get("reason", ""),
        ))
    db.commit()
    return len(blocks)


# ---------------------------------------------------------------------------
# 4) 学习历程聚合
# ---------------------------------------------------------------------------
def learning_journey(db: Session, limit: int = 30) -> dict:
    """聚合学习历程：记录 + 补强 + 掌握度变化，按时间倒序。"""
    records = db.scalars(
        select(StudyRecord).order_by(StudyRecord.study_date.desc(), StudyRecord.id.desc()).limit(limit)
    ).all()
    timeline = []
    for r in records:
        timeline.append({
            "type": "record", "date": str(r.study_date),
            "title": r.module or "综合学习",
            "detail": (r.content or "")[:160],
            "minutes": r.minutes + r.seconds // 60,
            "source": r.source,
            "weak_points": r.weak_points or [],
        })

    # 补强任务
    boosts = db.scalars(
        select(StudyTask).where(StudyTask.is_dynamic.is_(True))
        .order_by(StudyTask.task_date.desc()).limit(limit)
    ).all()
    for t in boosts:
        timeline.append({
            "type": "plan", "date": str(t.task_date),
            "title": t.title, "detail": (t.note or "")[:160],
            "minutes": t.planned_minutes, "tag": t.tag, "status": t.status,
        })

    timeline.sort(key=lambda x: (x["date"], 0 if x["type"] == "record" else 1), reverse=True)

    weak = db.scalars(
        select(KnowledgePoint).where(KnowledgePoint.status == "薄弱知识点")
        .order_by(KnowledgePoint.mastery)
    ).all()
    totals = defaultdict(int)
    for r in records:
        if r.module:
            totals[r.module] += r.minutes + r.seconds // 60

    return {
        "timeline": timeline[:limit],
        "weak_points": [{"name": p.name, "mastery": p.mastery,
                         "status": p.status} for p in weak],
        "module_hours": {k: round(v / 60, 2) for k, v in sorted(
            totals.items(), key=lambda kv: -kv[1])},
        "stats": {
            "total_records": len(records),
            "total_minutes": sum(r.minutes + r.seconds // 60 for r in records),
            "boosters": len(boosts),
        },
    }


# ---------------------------------------------------------------------------
# 5) 意图识别：区分「规划」「汇报」「提问」
# ---------------------------------------------------------------------------
PLAN_PATTERNS = [
    "今天学什么", "明天学什么", "后天学什么", "学什么", "怎么学",
    "规划", "安排", "计划", "该学", "学点啥", "做点什么",
]
REPORT_PATTERNS = [
    "做了", "错了", "对了", "学了", "练了", "刷了", "写了", "完成",
    "没学", "没做", "汇报", "小时", "分钟", "正确率", "太慢", "不会",
]
QUESTION_PATTERNS = [
    "怎么样", "如何", "为什么", "哪", "吗", "?", "？", "进度", "薄弱",
    "分析", "建议", "重点", "该不该", "能不能", "多少",
]


def detect_intent(text: str) -> str:
    """返回 plan / report / question。

    规则：先看是否有汇报特征（具体学习数据），再看是否是规划请求，最后归为提问。
    """
    t = (text or "").strip()
    if not t:
        return "question"

    has_report = any(p in t for p in REPORT_PATTERNS)
    has_plan = any(p in t for p in PLAN_PATTERNS)
    has_question = any(p in t for p in QUESTION_PATTERNS)

    # 明确的规划请求，且没有夹带具体学习数据
    if has_plan and not re.search(r"(?:做了|错了|对了|学了|练了|刷了)\s*\d", t):
        return "plan"
    # 有具体学习数据 → 汇报
    if has_report and not (has_question and not re.search(r"\d", t)):
        return "report"
    if has_plan:
        return "plan"
    return "question"


# ---------------------------------------------------------------------------
# 6) 本地答疑（无 Key 时也能回答常见问题）
# ---------------------------------------------------------------------------
def answer_question(db: Session, text: str, on: date | None = None) -> str:
    """基于真实数据回答常见问题，不依赖外部模型。"""
    on = on or date.today()
    t = (text or "").strip()
    phase = current_phase(db, on)
    profile = db.scalars(select(UserProfile).limit(1)).first()

    week_start = on - timedelta(days=on.weekday())
    week_records = db.scalars(
        select(StudyRecord).where(StudyRecord.study_date >= week_start,
                                  StudyRecord.study_date <= on)
    ).all()
    week_min = sum(r.minutes + r.seconds // 60 for r in week_records)
    target = int((profile.weekly_target_hours if profile else 9) * 60)
    ratio = round(week_min / target * 100) if target else 0

    weak_mods = recent_weak_modules(db, on, top=3)
    due = db.scalars(
        select(Mistake).where(Mistake.mastered.is_(False), Mistake.next_review_date <= on)
    ).all()
    weak_points = db.scalars(
        select(KnowledgePoint).where(KnowledgePoint.status == "薄弱知识点")
        .order_by(KnowledgePoint.mastery).limit(5)
    ).all()
    today_tasks = db.scalars(
        select(StudyTask).where(StudyTask.task_date == on).order_by(StudyTask.sort_order)
    ).all()

    phase_name = phase.name if phase else "未匹配阶段"
    phase_goal = phase.goal if phase else ""

    # 进度类
    if any(k in t for k in ["进度", "怎么样", "执行", "学了多少"]):
        return (
            f"📊 本周进度：已学 {week_min} 分钟 / 目标 {target} 分钟（{ratio}%）\n\n"
            f"当前阶段：{phase_name}\n{phase_goal}\n\n"
            f"今日任务：{len(today_tasks)} 项"
            + (f"（已完成 {sum(1 for x in today_tasks if x.status == 'done')} 项）" if today_tasks else "")
            + f"\n待复习错题：{len(due)} 道\n"
            f"近期薄弱模块：{'、'.join(weak_mods) if weak_mods else '暂未发现'}"
        )

    # 薄弱类
    if any(k in t for k in ["薄弱", "弱项", "哪里不行", "短板"]):
        lines = [f"🔍 近期薄弱模块：{'、'.join(weak_mods) if weak_mods else '暂未发现'}"]
        if weak_points:
            lines.append("\n薄弱知识点：")
            for p in weak_points:
                lines.append(f"· {p.name}（掌握度 {p.mastery}）")
        if due:
            lines.append(f"\n另有 {len(due)} 道错题今日到期，建议先清错题。")
        if not weak_mods and not weak_points:
            lines.append("\n还没有足够学习数据。汇报几次学习后我才能判断薄弱点。")
        return "\n".join(lines)

    # 重点类
    if any(k in t for k in ["重点", "该学什么", "学什么好", "建议"]):
        parts = [f"🎯 当前阶段：{phase_name}\n阶段目标：{phase_goal}"]
        if phase and phase.knowledge_scope:
            parts.append("阶段知识点范围：" + "、".join(phase.knowledge_scope))
        if phase and phase.study_method:
            parts.append("方法：" + phase.study_method)
        if weak_mods:
            parts.append(f"近期薄弱优先补：{'、'.join(weak_mods)}")
        if due:
            parts.append(f"今日到期错题 {len(due)} 道，建议先复习。")
        return "\n".join(parts)

    # 默认：给一个基于真实数据的概览
    return (
        f"我理解你的问题：「{t[:60]}」\n\n"
        f"先给你当前状态：\n"
        f"· 阶段：{phase_name}\n"
        f"· 本周已学 {week_min} 分钟（目标 {target}，{ratio}%）\n"
        f"· 今日任务 {len(today_tasks)} 项，待复习错题 {len(due)} 道\n"
        f"· 近期薄弱：{'、'.join(weak_mods) if weak_mods else '暂未发现'}\n\n"
        "你可以直接问我：\n"
        "· 「我的进度怎么样」\n"
        "· 「我的薄弱在哪」\n"
        "· 「现在该重点学什么」\n"
        "· 「今天学什么」（帮你规划当天）\n"
        "或者直接汇报学习，例如「资料分析做了20道错6道，学了1.5小时」。"
    )


# ---------------------------------------------------------------------------
# 7) 对话消息持久化
# ---------------------------------------------------------------------------
def save_message(db: Session, role: str, kind: str = "text",
                 content: str = "", payload: dict | None = None) -> CoachMessage:
    m = CoachMessage(
        role=role, kind=kind, content=content or "",
        payload=payload or {}, created_at_local=datetime.now(),
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    return m


def list_messages(db: Session, limit: int = 60) -> list[dict]:
    items = db.scalars(
        select(CoachMessage).order_by(CoachMessage.id.desc()).limit(limit)
    ).all()[::-1]
    return [{
        "id": x.id, "role": x.role, "kind": x.kind,
        "content": x.content, "payload": x.payload or {},
        "created_at": x.created_at_local.isoformat() if x.created_at_local else None,
    } for x in items]


def clear_messages(db: Session) -> int:
    items = db.scalars(select(CoachMessage)).all()
    for x in items:
        db.delete(x)
    db.commit()
    return len(items)


def mark_plan_applied(db: Session, message_id: int) -> bool:
    """把某条规划消息标记为已写入任务。"""
    m = db.get(CoachMessage, message_id)
    if not m:
        return False
    payload = dict(m.payload or {})
    payload["applied"] = True
    m.payload = payload
    db.commit()
    return True

