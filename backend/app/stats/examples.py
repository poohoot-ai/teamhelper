"""API 설계서 v1.3의 예시. stub 응답과 OpenAPI 예시에 함께 쓴다."""

from typing import Any

# API-075 응답
STATS: dict[str, Any] = {
    "period": "week",
    "start_date": "2026-12-14",
    "end_date": "2026-12-20",
    "has_records": True,
    "counts": {
        "walk": 5,
        "vet": 0,
        "grooming": 1,
    },
    "days_without_records": 1,
    "walk_trend": [
        {
            "week_start": "2026-12-14",
            "count": 5,
        },
    ],
}
