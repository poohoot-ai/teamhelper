"""API 설계서 v1.4의 예시. OpenAPI 예시에 쓴다."""

from typing import Any

# API-029 응답
ACTIVITY: dict[str, Any] = {
    "id": "0193a1b2-0051-7000-8000-000000000051",
    "activity_type": "walk",
    "title": "공원 산책",
    "description": None,
    "occurred_on": "2026-12-18",
    "date_source": "posting_default",
    "time_of_day": None,
    "occurred_time": None,
    "posted_at": "2026-12-18T01:00:00Z",
    "input_source": "text",
    "feed_posts": [
        {
            "type": "feed_post",
            "id": "0193a1b2-0060-7000-8000-000000000060",
            "date": "2026-12-18",
        },
    ],
}

# API-028 응답
ACTIVITIES: dict[str, Any] = {"items": [ACTIVITY], "next_cursor": None}

# API-030 요청
ACTIVITY_UPDATE: dict[str, Any] = {
    "activity_type": "walk",
    "title": "저녁 공원 산책",
    "description": "첫눈을 밟으며 걸음",
    "occurred_on": "2026-12-17",
    "time_of_day": "evening",
    "occurred_time": "19:30",
}

# API-030 응답. 연결된 게시물의 날짜는 그대로이다.
UPDATED_ACTIVITY: dict[str, Any] = ACTIVITY | ACTIVITY_UPDATE | {"date_source": "user"}
