"""API 설계서 v1.3의 예시. stub 응답과 OpenAPI 예시에 함께 쓴다."""

from typing import Any

# API-043 응답
WEIGHTS: dict[str, Any] = {
    "items": [
        {
            "id": "0193a1b2-0072-7000-8000-000000000072",
            "measured_on": "2026-12-18",
            "weight_kg": 4.2,
            "source": "chat",
            "medical_visit_id": None,
        },
    ],
    "next_cursor": None,
}

# API-046 응답
HEALTH_NOTES: dict[str, Any] = {
    "items": [
        {
            "id": "0193a1b2-0074-7000-8000-000000000074",
            "noted_on": "2026-12-18",
            "note_type": "symptom",
            "content": "산책 후 기침을 두 번 했어요.",
            "medical_visit_id": None,
        },
    ],
    "next_cursor": None,
}

# API-049 응답
MEDICAL_VISITS: dict[str, Any] = {
    "items": [
        {
            "id": "0193a1b2-0071-7000-8000-000000000071",
            "activity": {
                "type": "activity",
                "id": "0193a1b2-0053-7000-8000-000000000053",
                "date": "2026-11-15",
            },
            "visited_on": "2026-11-15",
            "hospital_name": "튼튼동물병원",
            "visit_type": "vaccination",
            "summary": "종합백신 2차 접종",
            "items": [
                {
                    "category": "vaccination",
                    "name": "DHPPL 2차",
                    "value": None,
                    "unit": None,
                    "note": None,
                },
            ],
            "document_type": "diagnosis",
            "entry_method": "extracted",
            "approved_at": "2026-12-18T01:00:00Z",
        },
    ],
    "next_cursor": None,
}

# API-050 응답
MEDICAL_VISIT: dict[str, Any] = {
    "id": "0193a1b2-0071-7000-8000-000000000071",
    "activity": {
        "type": "activity",
        "id": "0193a1b2-0053-7000-8000-000000000053",
        "date": "2026-11-15",
    },
    "visited_on": "2026-11-15",
    "hospital_name": "튼튼동물병원",
    "visit_type": "vaccination",
    "summary": "종합백신 2차 접종",
    "items": [
        {
            "category": "vaccination",
            "name": "DHPPL 2차",
            "value": None,
            "unit": None,
            "note": None,
        },
    ],
    "document_type": "diagnosis",
    "entry_method": "extracted",
    "approved_at": "2026-12-18T01:00:00Z",
}

# API-052 응답
MEDICAL_DOCUMENT: dict[str, Any] = {
    "id": "0193a1b2-0075-7000-8000-000000000075",
    "status": "review",
    "masked_count": 2,
    "unresolved_labels": [],
    "draft": {
        "visited_on": "2026-11-15",
        "hospital_name": None,
        "visit_type": "vaccination",
        "summary": "종합백신 2차 접종",
        "items": [
            {
                "category": "vaccination",
                "name": "DHPPL 2차",
                "value": None,
                "unit": None,
                "note": None,
            },
        ],
        "document_type": "diagnosis",
        "weight_kg": 4.1,
        "uncertain": [
            "hospital_name",
        ],
    },
    "duplicate_visits": [],
    "same_visit_activities": [],
    "medical_visit_id": None,
    "error_code": None,
    "expires_at": "2026-12-18T02:00:00Z",
}

# API-055 요청
MEDICAL_APPROVAL: dict[str, Any] = {
    "visited_on": "2026-11-15",
    "hospital_name": "튼튼동물병원",
    "visit_type": "vaccination",
    "summary": "종합백신 2차 접종",
    "items": [
        {
            "category": "vaccination",
            "name": "DHPPL 2차",
            "value": None,
            "unit": None,
            "note": None,
        },
    ],
    "document_type": "diagnosis",
    "weight_kg": 4.1,
    "acknowledge_duplicate": False,
    "visit_choice": "same_visit",
    "activity_id": "0193a1b2-0053-7000-8000-000000000053",
}

# API-095 요청
MEDICAL_VISIT_CREATE: dict[str, Any] = {
    "visited_on": "2026-11-15",
    "hospital_name": "튼튼동물병원",
    "visit_type": "vaccination",
    "summary": "종합백신 2차 접종",
    "items": [
        {
            "category": "vaccination",
            "name": "DHPPL 2차",
            "value": None,
            "unit": None,
            "note": None,
        },
    ],
    "document_type": "diagnosis",
    "weight_kg": 4.1,
    "acknowledge_duplicate": False,
    "visit_choice": "same_visit",
    "activity_id": "0193a1b2-0053-7000-8000-000000000053",
    "document_id": "0193a1b2-0075-7000-8000-000000000075",
}
