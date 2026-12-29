"""API 설계서 v1.3의 예시. stub 응답과 OpenAPI 예시에 함께 쓴다."""

from typing import Any

# API-032 응답
PHOTO_UPLOAD: dict[str, Any] = {
    "id": "0193a1b2-0160-7000-8000-000000000160",
    "status": "awaiting_confirmation",
    "photos": [
        {
            "id": "0193a1b2-0061-7000-8000-000000000061",
            "post_id": None,
            "position": None,
            "image_url": "/api/v1/pets/0193a1b2-0001-7000-8000-000000000001/photos/0193a1b2-0061-7000-8000-000000000061/image",
            "thumbnail_url": "/api/v1/pets/0193a1b2-0001-7000-8000-000000000001/photos/0193a1b2-0061-7000-8000-000000000061/image?size=thumbnail",
            "width": 2048,
            "height": 1536,
            "comment": "첫눈 오는 날 산책",
            "taken_on": None,
            "taken_source": None,
            "posted_at": "2026-12-18T01:00:00Z",
            "review_status": "passed",
            "review_reason": None,
        },
    ],
    "reviewed_count": 1,
    "groups": [
        {
            "photo_ids": [
                "0193a1b2-0061-7000-8000-000000000061",
            ],
            "label": "공원 산책",
            "content": "공원에서 산책했어",
            "activity_type": "walk",
            "activity_key": "a1",
            "activity_date": "2026-12-18",
            "uncertain": False,
        },
    ],
    "feed_posts": [],
    "expires_at": "2026-12-25T01:00:00Z",
}

# API-093 요청
CONFIRMATION: dict[str, Any] = {
    "groups": [
        {
            "photo_ids": [
                "0193a1b2-0061-7000-8000-000000000061",
            ],
            "content": "공원에서 산책했어",
            "activity_type": "walk",
            "activity_key": "a1",
            "activity_date": "2026-12-18",
            "tags": [
                "공원",
            ],
        },
    ],
}

# API-093 응답
FEED_POSTS: dict[str, Any] = {
    "items": [
        {
            "id": "0193a1b2-0060-7000-8000-000000000060",
            "content": "초코랑 공원에서 산책했어",
            "photos": [
                {
                    "id": "0193a1b2-0061-7000-8000-000000000061",
                    "post_id": "0193a1b2-0060-7000-8000-000000000060",
                    "position": 1,
                    "image_url": "/api/v1/pets/0193a1b2-0001-7000-8000-000000000001/photos/0193a1b2-0061-7000-8000-000000000061/image",
                    "thumbnail_url": "/api/v1/pets/0193a1b2-0001-7000-8000-000000000001/photos/0193a1b2-0061-7000-8000-000000000061/image?size=thumbnail",
                    "width": 2048,
                    "height": 1536,
                    "comment": "첫눈 오는 날 산책",
                    "taken_on": None,
                    "taken_source": None,
                    "posted_at": "2026-12-18T01:00:00Z",
                    "review_status": "passed",
                    "review_reason": None,
                },
            ],
            "tags": [
                "공원",
            ],
            "activity_date": "2026-12-18",
            "activity_date_source": "posting_default",
            "posted_at": "2026-12-18T01:00:00Z",
            "activity": {
                "type": "activity",
                "id": "0193a1b2-0051-7000-8000-000000000051",
                "date": "2026-12-18",
            },
        },
    ],
    "next_cursor": None,
}

# API-085 응답
FEED_POST: dict[str, Any] = {
    "id": "0193a1b2-0060-7000-8000-000000000060",
    "content": "초코랑 공원에서 산책했어",
    "photos": [
        {
            "id": "0193a1b2-0061-7000-8000-000000000061",
            "post_id": "0193a1b2-0060-7000-8000-000000000060",
            "position": 1,
            "image_url": "/api/v1/pets/0193a1b2-0001-7000-8000-000000000001/photos/0193a1b2-0061-7000-8000-000000000061/image",
            "thumbnail_url": "/api/v1/pets/0193a1b2-0001-7000-8000-000000000001/photos/0193a1b2-0061-7000-8000-000000000061/image?size=thumbnail",
            "width": 2048,
            "height": 1536,
            "comment": "첫눈 오는 날 산책",
            "taken_on": None,
            "taken_source": None,
            "posted_at": "2026-12-18T01:00:00Z",
            "review_status": "passed",
            "review_reason": None,
        },
    ],
    "tags": [
        "공원",
    ],
    "activity_date": "2026-12-18",
    "activity_date_source": "posting_default",
    "posted_at": "2026-12-18T01:00:00Z",
    "activity": {
        "type": "activity",
        "id": "0193a1b2-0051-7000-8000-000000000051",
        "date": "2026-12-18",
    },
}

# API-034 응답
PHOTO: dict[str, Any] = FEED_POST["photos"][0]

# API-033 응답
PHOTOS: dict[str, Any] = {"items": [PHOTO], "next_cursor": None}

# API-036 요청
PHOTO_UPDATE: dict[str, Any] = {"comment": "첫눈 오는 날", "taken_on": "2026-12-17"}

# API-036 응답
UPDATED_PHOTO: dict[str, Any] = PHOTO | PHOTO_UPDATE | {"taken_source": "user"}

# API-084 응답
FEED_MONTHS: dict[str, Any] = {
    "items": [{"month": "2026-12", "post_count": 12, "photo_count": 31}],
    "next_cursor": None,
}

# API-038 요청
ACTIVITY_LINK: dict[str, Any] = {"activity_id": "0193a1b2-0051-7000-8000-000000000051"}

# API-086 요청
FEED_POST_UPDATE: dict[str, Any] = {
    "content": "첫눈 오는 날 공원",
    "tags": [
        "첫눈",
        "공원",
    ],
    "activity_date": "2026-12-17",
    "update_linked_activity": True,
}
