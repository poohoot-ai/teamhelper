"""API 설계서 v1.4의 예시. OpenAPI 예시에 쓴다."""

from typing import Any

from app.activities.examples import ACTIVITY

# 예정 회차 (6.32)
OCCURRENCE: dict[str, Any] = {
    "id": "0193a1b2-0102-7000-8000-000000000102",
    "schedule_id": "0193a1b2-0101-7000-8000-000000000101",
    "title": "심장사상충 예방약",
    "schedule_type": "medication",
    "occurs_on": "2027-01-10",
    "start_time": "20:00",
    "is_recurring": True,
    "recurrence_text": "매월 10일",
    "status": "planned",
    "activity": None,
    "remind_at": "2027-01-09T21:00:00Z",
}

# API-070 응답
CALENDAR: dict[str, Any] = {
    "month": "2026-12",
    "days": [{"date": "2026-12-18", "activities": [ACTIVITY], "occurrences": []}],
}

# API-073 응답
SCHEDULE: dict[str, Any] = {
    "id": "0193a1b2-0101-7000-8000-000000000101",
    "title": "심장사상충 예방약",
    "schedule_type": "medication",
    "starts_on": "2027-01-10",
    "start_time": "20:00",
    "rrule": "FREQ=MONTHLY;BYMONTHDAY=10",
    "ends_on": "2027-06-10",
    "recurrence_text": "매월 10일",
    "next_occurs_on": "2027-01-10",
}

# API-089 응답
SCHEDULES: dict[str, Any] = {"items": [SCHEDULE], "next_cursor": None}

# API-071 요청
OCCURRENCE_UPDATE: dict[str, Any] = {
    "title": "예방약 먹이기",
    "occurs_on": "2027-01-11",
    "start_time": "21:00",
    "status": "done",
    "activity_id": "0193a1b2-0054-7000-8000-000000000054",
}

# API-071 응답
UPDATED_OCCURRENCE: dict[str, Any] = OCCURRENCE | {
    "title": "예방약 먹이기",
    "occurs_on": "2027-01-11",
    "start_time": "21:00",
    "status": "done",
    "activity": {
        "type": "activity",
        "id": "0193a1b2-0054-7000-8000-000000000054",
        "date": "2027-01-11",
    },
    "remind_at": "2027-01-10T21:00:00Z",
}

# API-073 요청
SCHEDULE_UPDATE: dict[str, Any] = {
    "title": "심장사상충 예방약",
    "schedule_type": "medication",
    "start_time": "20:00",
    "rrule": "FREQ=MONTHLY;BYMONTHDAY=10",
    "ends_on": "2027-06-10",
    "apply_from": "2027-01-10",
}
