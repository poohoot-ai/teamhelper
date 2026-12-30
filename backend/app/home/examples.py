"""API 설계서 v1.4의 예시. OpenAPI 예시에 쓴다."""

from typing import Any

from app.activities.examples import ACTIVITY
from app.feed.examples import FEED_POST
from app.health.examples import HEALTH_NOTES, MEDICAL_VISITS
from app.schedules.examples import OCCURRENCE

# API-019 응답
HOME: dict[str, Any] = {
    "recent_posts": [FEED_POST],
    "recent_activities": [ACTIVITY],
    "recent_health_notes": HEALTH_NOTES["items"],
    "recent_medical_visits": MEDICAL_VISITS["items"],
    "upcoming_occurrences": [OCCURRENCE],
}
