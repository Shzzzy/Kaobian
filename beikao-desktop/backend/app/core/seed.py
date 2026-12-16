"""首次安装种子数据：把用户已确认的备考档案、7 阶段规划、科目写入本地库。"""
from __future__ import annotations

from datetime import date
from sqlalchemy.orm import Session

from app.core.database import SessionLocal, init_db
from app.models import UserProfile, ExamTarget, StudyPhase, Subject


PHASES = [
    dict(code="p1", name="启动期", start_date="2026-12-01", end_date="2027-01-31",
         goal="建立全局认知，知道行测申论考什么；跟完方法精讲入门",
         knowledge_scope=["行测五大模块", "申论题型认知"],
         study_method="跟线上基础班/闲鱼二手系统班方法精讲。工作日只跟一个模块方法课+当堂练习；周末资料分析/判断推理分块练+申论小题1道。行测:申论≈6:4。",
         recommended_resources=["粉笔980系统班方法精讲（二手带讲义）", "一套真题摸底"],
         weekly_schedule={"工作日": "1h 方法课+练习", "周末": "各2h 模块训练+申论小题"},
         test_plan="用一套真题做摸底，了解题型",
         acceptance_criteria="能说清行测5大模块考什么，已建错题本与信息入口",
         risk_strategy="风险：一上来买线下全程班/协议班被套牢。应对：先买线上体系跟满4-6周再决定。",
         sort_order=1),
    dict(code="p2", name="省考首轮选岗演练", start_date="2027-02-01", end_date="2027-03-31",
         goal="系统班进入强化刷题，看清自己能报哪些岗",
         knowledge_scope=["限时刷题", "申论小题", "选岗条件"],
         study_method="工作日限时刷题+错题复盘；周末分模块限时+申论小题。申论只练概括/对策/分析，不碰大作文成篇。",
         recommended_resources=["省考职位表（近3年）", "申论小题答题模板"],
         weekly_schedule={"工作日": "1h 限时练+复盘", "周末": "各2h 分模块限时+申论小题"},
         test_plan="省考3月笔试可观摩，不强求",
         acceptance_criteria="完成一次完整选岗演练，明确可报岗位清单",
         risk_strategy="风险：职位表字段看不懂、基层经历认定不清。应对：打电话咨询招录单位，以官方答复为准。",
         sort_order=2),
    dict(code="p3", name="事业编主攻轮①", start_date="2027-04-01", end_date="2027-05-31",
         goal="全年第一次编制内实战，事业编为主攻",
         knowledge_scope=["行测", "综合基础知识（法律/政治/经济）"],
         study_method="行测照旧；碎片时间补综合基础知识中的法律、政治、经济高频点；周末限时整卷手感训练。",
         recommended_resources=["公基高频精简资料", "事业编真题整卷"],
         weekly_schedule={"工作日": "1h 行测+碎片公基", "周末": "各2h 整卷/专项限时"},
         test_plan="2027年4月下旬事业单位统考笔试（实战①）",
         acceptance_criteria="完成第一次事业编实战，拿到真实分数反馈",
         risk_strategy="风险：公告错过报名。应对：设日历提醒，公告期每天早晚各刷一次。",
         sort_order=3),
    dict(code="p4", name="复盘与补强期", start_date="2027-06-01", end_date="2027-08-31",
         goal="根据4月实战结果，专项补强薄弱模块",
         knowledge_scope=["薄弱模块TOP3"],
         study_method="按实战暴露的薄弱模块做专项训练；闲鱼单科课只补缺口不买全家桶。保持行测手感，申论小题不断。",
         recommended_resources=["薄弱模块对应单科课"],
         weekly_schedule={"工作日": "1h 专项补强", "周末": "各2h 整卷+复盘"},
         test_plan="无大考，重在补强",
         acceptance_criteria="薄弱模块专项提升，形成稳定正确率",
         risk_strategy="风险：考完松懈断档两个月。应对：设最低保底量（每周至少1次整卷+3次小题）。",
         sort_order=4),
    dict(code="p5", name="事业编主攻轮②+国考报名", start_date="2027-09-01", end_date="2027-10-31",
         goal="第二次事业编实战，国考顺带报名不单独开线",
         knowledge_scope=["行测保持", "国考选岗"],
         study_method="沿用同一套行测底子；国考不买专用课、不分备考时间。保持每周9小时节奏。",
         recommended_resources=["学信网学历认证", "补招报名材料"],
         weekly_schedule={"工作日": "1h", "周末": "各2h"},
         test_plan="2027年9月补招笔试（实战②）",
         acceptance_criteria="完成第二次事业编实战+国考报名",
         risk_strategy="风险：国考分散精力。应对：只花报名当天的选岗时间，不加备考线。",
         sort_order=5),
    dict(code="p6", name="国考练手+省考冲刺启动", start_date="2027-11-01", end_date="2027-12-31",
         goal="国考练手，学习重心切到省考真题整卷",
         knowledge_scope=["省考真题整卷", "错题按模块重排"],
         study_method="11月底国考练手；12月切到省考真题整卷模考，每周1套行测整卷严格计时+申论小题组合。工作日回调到错题复盘，不再开新方法课。",
         recommended_resources=["近5年福建省考真题整卷", "模考计时表"],
         weekly_schedule={"工作日": "1h 错题复盘", "周末": "各2h 整卷计时"},
         test_plan="2027年11月底国考笔试（练手）",
         acceptance_criteria="国考练手完成，进入省考真题模考节奏",
         risk_strategy="风险：把国考当主力，偏离事业编主攻。应对：国考只练手，考完立即切省考。",
         sort_order=6),
    dict(code="p7", name="省考冲刺轮", start_date="2028-01-01", end_date="2028-03-31",
         goal="全年最精准的一次冲刺，套题模考+错题复盘",
         knowledge_scope=["套题模考", "错题复盘"],
         study_method="以套题模考+错题复盘为主，保持手感，不学新东西。每周1套行测整卷严格计时+申论小题组合。",
         recommended_resources=["近3年省考真题整套"],
         weekly_schedule={"工作日": "1h 套题+复盘", "周末": "各2h 整卷计时"},
         test_plan="2028年3月福建省考笔试（冲刺上岸）",
         acceptance_criteria="3月省考笔试，完成最精准一次冲刺",
         risk_strategy="风险：冲刺期学新东西打乱节奏。应对：只做套题+复盘，不开新方法课。",
         sort_order=7),
]

SUBJECTS = [
    ("资料分析", "行测", 1), ("判断推理", "行测", 2), ("言语理解", "行测", 3),
    ("数量关系", "行测", 4), ("常识判断", "行测", 5),
    ("申论小题", "申论", 6), ("申论大作文", "申论", 7),
    ("公基(法律)", "公基", 8), ("公基(政治)", "公基", 9), ("公基(经济)", "公基", 10),
    ("时政", "公基", 11), ("省情", "公基", 12),
]

EXAM_TARGETS = [
    dict(name="2027上半年事业单位统考", category="事业单位", priority=1,
         exam_date="2027-04-25", date_is_estimate=True, notes="实战①，预估4月下旬，以官方公告为准"),
    dict(name="2027下半年事业单位补招", category="事业单位", priority=1,
         exam_date="2027-09-25", date_is_estimate=True, notes="实战②，预估9月，以官方公告为准"),
    dict(name="2028福建省考", category="省考", priority=2,
         exam_date="2028-03-18", date_is_estimate=True, notes="冲刺上岸，预估3月，以官方公告为准"),
    dict(name="2028国考", category="国考", priority=3,
         exam_date="2027-11-28", date_is_estimate=True, notes="练手，预估11月底，以官方公告为准"),
]


def _d(s: str | None):
    return date.fromisoformat(s) if s else None


def seed_if_empty(db: Session) -> None:
    """仅当对应表为空时写入种子数据，不覆盖用户已有数据。"""
    changed = False
    if db.query(UserProfile).count() == 0:
        db.add(UserProfile(
            name="", region="厦门", education="全日制本科",
            major_name="材料成型及控制工程", major_category="机械类",
            political_status="非中共党员", ethnicity="汉族", work_state="在职备考",
            weekday_hours=1, weekend_hours=2, weekly_target_hours=9,
            budget_min=500, budget_max=1000,
            plan_start=date(2026, 12, 1), plan_end=date(2028, 3, 31),
            experience_level="零基础",
            notes="按 PB 规划：事业编主攻、省考冲刺、国考练手；只考虑厦门岗位。基层工作经历以官方认定为准。",
        ))
        changed = True
    if db.query(StudyPhase).count() == 0:
        for p in PHASES:
            row = dict(p)
            row["start_date"] = _d(row["start_date"])
            row["end_date"] = _d(row["end_date"])
            db.add(StudyPhase(**row))
        changed = True
    if db.query(Subject).count() == 0:
        for name, cat, order in SUBJECTS:
            db.add(Subject(name=name, category=cat, sort_order=order))
        changed = True
    if db.query(ExamTarget).count() == 0:
        for t in EXAM_TARGETS:
            row = dict(t)
            row["exam_date"] = _d(row["exam_date"])
            db.add(ExamTarget(**row))
        changed = True
    if changed:
        db.commit()


def run_seed() -> None:
    init_db()
    db = SessionLocal()
    try:
        seed_if_empty(db)
    finally:
        db.close()
