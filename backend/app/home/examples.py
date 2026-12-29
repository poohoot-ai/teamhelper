"""API 설계서 v1.4의 예시. OpenAPI 예시에 쓴다."""

from typing import Any

from app.activities.examples import ACTIVITY
from app.feed.examples import FEED_POST
from app.health.examples import HEALTH_NOTES, MEDICAL_VISITS

# API-019 응답
HOME: dict[str, Any] = {
    "recent_posts": [FEED_POST],
    "recent_activities": [ACTIVITY],
    "recent_health_notes": HEALTH_NOTES["items"],
    "recent_medical_visits": MEDICAL_VISITS["items"],
    "upcoming_occurrences": [
        {
            "id": "0193a1b2-0102-7000-8000-000000000102",
            "schedule_id": "0193a1b2-0101-7000-8000-000000000101",
            "title": "심장사상충 예방약",
            "schedule_type": "medication",
            "occurs_on": "2027-01-10",
            "start_time": "20:00",
            "is_recurring": True,
            "recurrence_text": None,
            "status": "planned",
            "activity": None,
            "remind_at": "2027-01-09T21:00:00Z",
        },
    ],
}
