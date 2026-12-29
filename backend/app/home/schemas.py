"""홈 요약 응답 모델 (API 설계서 6.32, 6.40)."""

import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel

from app.activities.schemas import Activity, ClockTime
from app.core.schemas import Ref
from app.feed.schemas import FeedPost
from app.health.schemas import HealthNote, MedicalVisit


class Occurrence(BaseModel):
    """일정 회차 (6.32)"""

    id: uuid.UUID
    schedule_id: uuid.UUID
    title: str
    schedule_type: Literal[
        "vet",
        "medication",
        "vaccination",
        "grooming",
        "hygiene",
        "walk",
        "exercise",
        "care",
        "training",
        "outing",
        "other",
    ]
    occurs_on: date
    start_time: ClockTime | None
    is_recurring: bool
    recurrence_text: str | None
    status: Literal["planned", "done", "skipped"]
    activity: Ref | None
    remind_at: datetime | None


class Home(BaseModel):
    """홈 요약 (6.40). 기록이 없으면 각 목록이 비어 있다."""

    recent_posts: list[FeedPost]
    recent_activities: list[Activity]
    recent_health_notes: list[HealthNote]
    recent_medical_visits: list[MedicalVisit]
    upcoming_occurrences: list[Occurrence]
