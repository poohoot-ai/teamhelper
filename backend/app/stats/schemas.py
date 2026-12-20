"""활동 통계 응답 모델 (API 설계서 6.28, 6.36, 6.37)."""

from datetime import date
from typing import Literal

from pydantic import BaseModel

Period = Literal["week", "month"]


class ActivityCounts(BaseModel):
    """활동 횟수 (6.28)"""

    walk: int
    vet: int
    grooming: int


class TrendPoint(BaseModel):
    """주별 산책 횟수 (6.36). 그 주에 활동 기록이 없으면 count는 null이다."""

    week_start: date
    count: int | None


class Stats(BaseModel):
    """활동 통계 (6.37). 기록이 없으면 counts는 0이 아니라 null이다."""

    period: Period
    start_date: date
    end_date: date
    has_records: bool
    counts: ActivityCounts | None
    days_without_records: int
    walk_trend: list[TrendPoint]
