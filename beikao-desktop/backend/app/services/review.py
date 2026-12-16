"""自适应间隔复习：按实际表现调整间隔（失败缩短、连续掌握延长）。"""
from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Mistake, ReviewTask

# 间隔阶梯（天）：阶段 1→2→3→4→5；失败回退一阶，最短 1 天
INTERVALS = [1, 2, 4, 7, 15, 30]


def _interval(stage: int) -> int:
    idx = max(0, min(len(INTERVALS) - 1, stage - 1))
    return INTERVALS[idx]


def schedule_next(db: Session, mistake: Mistake, passed: bool) -> ReviewTask:
    if passed:
        mistake.review_stage = min(mistake.review_stage + 1, len(INTERVALS))
    else:
        mistake.review_stage = max(1, mistake.review_stage - 1)
        mistake.repeat_count += 1
    gap = _interval(mistake.review_stage)
    next_date = date.today() + timedelta(days=gap)
    mistake.next_review_date = next_date
    mistake.last_review_date = date.today()

    task = ReviewTask(
        mistake_id=mistake.id,
        due_date=next_date,
        stage=mistake.review_stage,
        status="pending",
    )
    db.add(task)
    return task


def create_initial_review(db: Session, mistake: Mistake) -> None:
    mistake.review_stage = 1
    mistake.next_review_date = date.today() + timedelta(days=_interval(1))
    db.add(ReviewTask(
        mistake_id=mistake.id,
        due_date=mistake.next_review_date,
        stage=1,
        status="pending",
    ))


def due_reviews(db: Session, on: date | None = None) -> list[Mistake]:
    on = on or date.today()
    stmt = (
        select(Mistake)
        .where(Mistake.mastered.is_(False))
        .where(Mistake.next_review_date <= on)
        .order_by(Mistake.next_review_date)
    )
    return list(db.scalars(stmt))
