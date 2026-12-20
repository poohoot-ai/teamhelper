"""API 설계서 v1.3의 예시. stub 응답과 OpenAPI 예시에 함께 쓴다."""

from typing import Any

# API-020 응답
CONVERSATION: dict[str, Any] = {
    "id": "0193a1b2-0031-7000-8000-000000000031",
    "title": "첫눈 산책 기록",
    "state": "idle",
    "last_message_at": "2026-12-18T01:00:00Z",
    "created_at": "2026-12-18T01:00:00Z",
}

# API-024 응답
MESSAGES: dict[str, Any] = {
    "items": [
        {
            "id": "0193a1b2-0042-7000-8000-000000000042",
            "role": "assistant",
            "content": "산책 기록을 저장했어요.",
            "input_source": None,
            "photo_upload_id": None,
            "photo_ids": [],
            "cards": [
                {
                    "kind": "saved",
                    "title": "산책 기록을 저장했어요",
                    "body": None,
                    "target": {
                        "type": "activity",
                        "id": "0193a1b2-0051-7000-8000-000000000051",
                        "date": "2026-12-18",
                    },
                    "target_deleted": False,
                    "details": [
                        {
                            "label": "활동일",
                            "value": "2026-12-18",
                            "badge": "posting_default",
                        },
                    ],
                    "post_ids": [],
                    "photo_upload_id": None,
                    "actions": [],
                },
            ],
            "sources": [],
            "created_at": "2026-12-18T01:00:00Z",
        },
    ],
    "next_cursor": None,
}

# API-025 요청
MESSAGE_CREATE: dict[str, Any] = {
    "content": "초코랑 공원에서 산책했어",
    "input_source": "text",
    "photo_upload_id": "0193a1b2-0160-7000-8000-000000000160",
}

# API-025 응답
CHAT_REPLY: dict[str, Any] = {
    "user_message": {
        "id": "0193a1b2-0041-7000-8000-000000000041",
        "role": "user",
        "content": "초코랑 공원에서 산책했어",
        "input_source": "text",
        "photo_upload_id": None,
        "photo_ids": [],
        "cards": [],
        "sources": [],
        "created_at": "2026-12-18T01:00:00Z",
    },
    "assistant_message": {
        "id": "0193a1b2-0042-7000-8000-000000000042",
        "role": "assistant",
        "content": "산책 기록을 저장했어요.",
        "input_source": None,
        "photo_upload_id": None,
        "photo_ids": [],
        "cards": [
            {
                "kind": "saved",
                "title": "산책 기록을 저장했어요",
                "body": None,
                "target": {
                    "type": "activity",
                    "id": "0193a1b2-0051-7000-8000-000000000051",
                    "date": "2026-12-18",
                },
                "target_deleted": False,
                "details": [
                    {
                        "label": "활동일",
                        "value": "2026-12-18",
                        "badge": "posting_default",
                    },
                ],
                "post_ids": [],
                "photo_upload_id": None,
                "actions": [],
            },
        ],
        "sources": [],
        "created_at": "2026-12-18T01:00:00Z",
    },
    "conversation_state": "idle",
}
