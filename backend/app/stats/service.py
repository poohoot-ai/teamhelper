"""활동 통계. activities만 센다(사진, 문서, 일정 완료는 세지 않는다)."""

import calendar
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.activities.models import Activity
from app.core.clock import today_kst
from app.pets.models import Pet
from app.stats.schemas import ActivityCounts, Period, Stats, TrendPoint

TREND_WEEKS = 5


def _week_start(day: date) -> date:
    return day - timedelta(days=day.weekday())


def _bounds(period: Period, day: date) -> tuple[date, date]:
    if period == "week":
        start = _week_start(day)
        return start, start + timedelta(days=6)
    last_day = calendar.monthrange(day.year, day.month)[1]
    return day.replace(day=1), day.replace(day=last_day)


def read_stats(session: Session, pet: Pet, period: Period, day: date | None) -> Stats:
    today = today_kst()
    start, end = _bounds(period, day or today)
    # 지난 기간을 보면 그 기간의 마지막 주, 이번 기간이면 이번 주까지 5주를 보여준다.
    last_week = _week_start(min(end, today))
    weeks = [last_week - timedelta(weeks=ago) for ago in reversed(range(TREND_WEEKS))]

    rows = session.execute(
        select(Activity.occurred_on, Activity.activity_type, func.count())
        .where(
            Activity.pet_id == pet.id,
            Activity.occurred_on >= min(start, weeks[0]),
            Activity.occurred_on <= max(end, last_week + timedelta(days=6)),
        )
        .group_by(Activity.occurred_on, Activity.activity_type)
    ).all()

    counts = {"walk": 0, "vet": 0, "grooming": 0}
    recorded_days: set[date] = set()
    trend: dict[date, int | None] = dict.fromkeys(weeks)
    for occurred_on, activity_type, count in rows:
        if start <= occurred_on <= end:
            recorded_days.add(occurred_on)
            if activity_type in counts:
                counts[activity_type] += count
        week = _week_start(occurred_on)
        if week in trend:
            trend[week] = (trend[week] or 0) + (count if activity_type == "walk" else 0)

    passed_days = max((min(end, today) - start).days + 1, 0)
    return Stats(
        period=period,
        start_date=start,
        end_date=end,
        has_records=bool(recorded_days),
        counts=ActivityCounts(**counts) if recorded_days else None,
        days_without_records=passed_days - sum(day <= today for day in recorded_days),
        walk_trend=[TrendPoint(week_start=week, count=count) for week, count in trend.items()],
    )
