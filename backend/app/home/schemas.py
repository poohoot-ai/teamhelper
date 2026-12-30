"""홈 요약 응답 모델 (API 설계서 6.40)."""

from pydantic import BaseModel

from app.activities.schemas import Activity
from app.feed.schemas import FeedPost
from app.health.schemas import HealthNote, MedicalVisit
from app.schedules.schemas import Occurrence


class Home(BaseModel):
    """홈 요약 (6.40). 기록이 없으면 각 목록이 비어 있다."""

    recent_posts: list[FeedPost]
    recent_activities: list[Activity]
    recent_health_notes: list[HealthNote]
    recent_medical_visits: list[MedicalVisit]
    upcoming_occurrences: list[Occurrence]
