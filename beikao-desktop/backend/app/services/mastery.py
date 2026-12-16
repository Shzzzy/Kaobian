"""知识点掌握度计算：综合练习表现、复习结果，而非仅凭用户勾选。"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.models import KnowledgePoint, MasteryRecord

# 阶段权重：练习占 60%，复习表现占 25%，测试时间新鲜度占 15%
EXERCISE_WEIGHT = 0.60
REVIEW_WEIGHT = 0.25
FRESHNESS_WEIGHT = 0.15

STATUS_BY_MASTERY = [
    (85, "熟练掌握"),
    (70, "初步掌握"),
    (40, "待练习"),
    (20, "已完成初学"),
    (1, "学习中"),
    (0, "未学习"),
]


def _freshness(last_test: datetime | None) -> float:
    """距上次测试越近，新鲜度越高；30 天以上衰减到 0。"""
    if last_test is None:
        return 0.0
    days = (datetime.now() - last_test).days
    return max(0.0, 1.0 - days / 30.0)


def compute_mastery(point: KnowledgePoint) -> float:
    accuracy = point.accuracy if point.exercise_count > 0 else 0.0
    review_bonus = min(1.0, point.review_count / 5.0)
    fresh = _freshness(point.last_test_date)
    score = (
        EXERCISE_WEIGHT * accuracy
        + REVIEW_WEIGHT * review_bonus
        + FRESHNESS_WEIGHT * fresh
    ) * 100
    return round(max(0.0, min(100.0, score)), 2)


def status_for(mastery: float) -> str:
    for threshold, label in STATUS_BY_MASTERY:
        if mastery >= threshold:
            return label
    return "未学习"


def apply_exercise(db: Session, point: KnowledgePoint, exercises: int, correct: int,
                   evidence: str, note: str = "") -> KnowledgePoint:
    """根据一次练习更新掌握度，并留下可追溯记录。"""
    before = point.mastery
    point.exercise_count += exercises
    point.correct_count += correct
    point.accuracy = round(point.correct_count / point.exercise_count, 4) if point.exercise_count else 0.0
    point.last_test_date = datetime.now().date()
    if note:
        point.last_error_reason = note
    point.mastery = compute_mastery(point)
    point.status = status_for(point.mastery)
    if point.mastery < 40 and point.exercise_count >= 3:
        point.status = "薄弱知识点"

    db.add(MasteryRecord(
        point_id=point.id,
        recorded_at=datetime.now(),
        mastery_before=before,
        mastery_after=point.mastery,
        evidence=evidence,
        accuracy=point.accuracy,
        note=note,
    ))
    db.flush()
    return point
