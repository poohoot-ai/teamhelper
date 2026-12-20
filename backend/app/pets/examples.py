"""API 설계서 v1.3의 예시. stub 응답과 OpenAPI 예시에 함께 쓴다."""

from typing import Any

# API-016 응답
PETS: dict[str, Any] = {
    "items": [
        {
            "id": "0193a1b2-0001-7000-8000-000000000001",
            "name": "초코",
            "species": "dog",
            "age_value": 3,
            "age_unit": "year",
            "age_reference_date": "2026-12-18",
            "birth_date": "2023-04-02",
            "adopted_on": None,
            "display_age": "3살",
            "profile_photo_url": None,
        },
    ],
    "next_cursor": None,
}

# API-017 요청
PET_CREATE: dict[str, Any] = {
    "name": "초코",
    "species": "dog",
    "age_value": 3,
    "age_unit": "year",
    "birth_date": "2023-04-02",
    "adopted_on": "2023-06-10",
}

# API-017 응답
PET: dict[str, Any] = {
    "id": "0193a1b2-0001-7000-8000-000000000001",
    "name": "초코",
    "species": "dog",
    "age_value": 3,
    "age_unit": "year",
    "age_reference_date": "2026-12-18",
    "birth_date": "2023-04-02",
    "adopted_on": None,
    "display_age": "3살",
    "profile_photo_url": None,
}
