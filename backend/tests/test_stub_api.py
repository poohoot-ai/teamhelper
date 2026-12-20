"""시연용 API 주소와 입력 검사. 응답은 설계서 예시(stub)이다."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.auth.examples import ME
from app.chat import examples as chat
from app.core.clock import today_kst
from app.core.ids import uuid7
from app.feed import examples as feed
from app.health import examples as health
from app.main import app
from app.pets import examples as pets
from app.stats.examples import STATS

client = TestClient(app, follow_redirects=False)

ID = "0193a1b2-0001-7000-8000-000000000001"
PET = f"/api/v1/pets/{ID}"
TALK = f"/api/v1/conversations/{ID}/messages"
UPLOAD = f"{PET}/photo-uploads/{ID}"
DOCUMENT = f"{PET}/medical-documents/{ID}"
IMAGE = ("a.jpg", b"image", "image/jpeg")
MANUAL_VISIT = health.MEDICAL_VISIT | {"entry_method": "manual"}

# (API ID, 메서드, 경로, 요청, 상태 코드, 응답)
CASES: list[tuple[str, str, str, dict[str, Any], int, Any]] = [
    ("003", "POST", "/api/v1/auth/refresh", {}, 204, None),
    ("004", "POST", "/api/v1/auth/logout", {}, 204, None),
    ("007", "GET", "/api/v1/me", {}, 200, ME),
    ("016", "GET", "/api/v1/pets", {}, 200, pets.PETS),
    ("017", "POST", "/api/v1/pets", {"json": pets.PET_CREATE}, 201, pets.PET),
    ("020", "POST", "/api/v1/conversations", {}, 201, chat.CONVERSATION),
    ("024", "GET", TALK, {}, 200, chat.MESSAGES),
    ("025", "POST", TALK, {"json": chat.MESSAGE_CREATE}, 200, chat.CHAT_REPLY),
    (
        "032",
        "POST",
        f"{PET}/photo-uploads",
        {"files": [("files", IMAGE)] * 10},
        202,
        feed.PHOTO_UPLOAD,
    ),
    ("092", "GET", UPLOAD, {}, 200, feed.PHOTO_UPLOAD),
    ("093", "POST", f"{UPLOAD}/confirmation", {"json": feed.CONFIRMATION}, 201, feed.FEED_POSTS),
    ("094", "DELETE", UPLOAD, {}, 204, None),
    ("083", "GET", f"{PET}/feed", {}, 200, feed.FEED_POSTS),
    ("085", "GET", f"{PET}/feed-posts/{ID}", {}, 200, feed.FEED_POST),
    (
        "086",
        "PATCH",
        f"{PET}/feed-posts/{ID}",
        {"json": feed.FEED_POST_UPDATE},
        200,
        feed.FEED_POST,
    ),
    ("087", "DELETE", f"{PET}/feed-posts/{ID}", {}, 204, None),
    ("043", "GET", f"{PET}/weights", {}, 200, health.WEIGHTS),
    ("046", "GET", f"{PET}/health-notes", {}, 200, health.HEALTH_NOTES),
    ("049", "GET", f"{PET}/medical-visits", {}, 200, health.MEDICAL_VISITS),
    (
        "095",
        "POST",
        f"{PET}/medical-visits",
        {"json": health.MEDICAL_VISIT_CREATE},
        201,
        MANUAL_VISIT,
    ),
    (
        "052",
        "POST",
        f"{PET}/medical-documents",
        {"files": {"file": IMAGE}, "data": {"conversation_id": ID, "consent": "true"}},
        202,
        health.MEDICAL_DOCUMENT,
    ),
    ("053", "GET", DOCUMENT, {}, 200, health.MEDICAL_DOCUMENT),
    ("054", "POST", f"{DOCUMENT}/masking-confirmation", {}, 202, health.MEDICAL_DOCUMENT),
    (
        "055",
        "POST",
        f"{DOCUMENT}/approval",
        {"json": health.MEDICAL_APPROVAL},
        201,
        health.MEDICAL_VISIT,
    ),
    ("056", "DELETE", DOCUMENT, {}, 204, None),
    ("075", "GET", f"{PET}/stats?period=week", {}, 200, STATS),
]


def _send(method: str, path: str, request: dict[str, Any]):
    return client.request(method, path, headers={"Idempotency-Key": str(uuid7())}, **request)


@pytest.mark.parametrize(
    ("method", "path", "request_", "status", "body"),
    [case[1:] for case in CASES],
    ids=[f"API-{case[0]}" for case in CASES],
)
def test_stub_returns_design_example(
    method: str, path: str, request_: dict[str, Any], status: int, body: Any
):
    response = _send(method, path, request_)
    assert response.status_code == status, response.text
    assert (response.json() if response.content else None) == body


def test_social_login_stub_redirects():
    start = client.get("/api/v1/auth/oauth/kakao/start")
    assert start.status_code == 302
    finish = client.get(start.headers["location"])
    assert (finish.status_code, finish.headers["location"]) == (302, "/login?result=logged_in")
    cancelled = client.get("/api/v1/auth/oauth/google/callback?state=x&error=access_denied")
    assert cancelled.headers["location"] == "/login?result=cancelled"
    assert client.get("/api/v1/auth/oauth/naver/start").status_code == 400


def test_photo_image_is_private_jpeg():
    response = client.get(f"{PET}/photos/{ID}/image?size=thumbnail")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    assert response.headers["cache-control"] == "private"
    assert response.content.startswith(b"\xff\xd8")


GROUP = feed.CONFIRMATION["groups"][0]
VISIT = health.MEDICAL_APPROVAL


@pytest.mark.parametrize(
    ("method", "path", "request_", "field"),
    [
        ("POST", TALK, {"json": {"content": " ", "input_source": "text"}}, "content"),
        ("POST", TALK, {"json": {"content": "가" * 2001, "input_source": "text"}}, "content"),
        ("POST", f"{PET}/photo-uploads", {"files": [("files", IMAGE)] * 11}, "files"),
        ("POST", f"{PET}/photo-uploads", {}, "files"),
        ("POST", f"{UPLOAD}/confirmation", {"json": {"groups": [GROUP, GROUP]}}, "groups"),
        (
            "PATCH",
            f"{PET}/feed-posts/{ID}",
            {"json": {"activity_date": "2999-01-01"}},
            "activity_date",
        ),
        ("PATCH", f"{PET}/feed-posts/{ID}", {"json": {"activity_date": None}}, "activity_date"),
        ("POST", f"{DOCUMENT}/approval", {"json": VISIT | {"activity_id": None}}, "activity_id"),
        ("POST", f"{DOCUMENT}/approval", {"json": VISIT | {"weight_kg": 151}}, "weight_kg"),
        ("GET", f"{PET}/feed?date_from=2026-12-02&date_to=2026-12-01", {}, "date_to"),
        ("GET", f"{PET}/feed?limit=101", {}, "limit"),
        ("GET", f"{PET}/stats", {}, "period"),
        ("GET", "/api/v1/pets/not-a-uuid/feed", {}, "pet_id"),
    ],
)
def test_bad_input_is_400(method: str, path: str, request_: dict[str, Any], field: str):
    response = _send(method, path, request_)
    assert response.status_code == 400, response.text
    assert response.json()["error"]["code"] == "validation_error"
    assert field in {detail["field"] for detail in response.json()["error"]["details"]}


def test_medical_document_needs_consent():
    response = _send(
        "POST",
        f"{PET}/medical-documents",
        {"files": {"file": IMAGE}, "data": {"conversation_id": ID, "consent": "false"}},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "consent_required"


def test_today_is_accepted():
    body = feed.FEED_POST_UPDATE | {"activity_date": today_kst().isoformat()}
    assert _send("PATCH", f"{PET}/feed-posts/{ID}", {"json": body}).status_code == 200


def test_openapi_matches_contract():
    schema = client.get("/openapi.json").json()
    operations = [
        operation
        for path, methods in schema["paths"].items()
        if path.startswith("/api/v1")
        for operation in methods.values()
    ]
    expected = {case[0] for case in CASES} | {"005", "006", "035"}
    assert len(operations) == len(expected)
    for api_id in expected:
        assert any(f"(API-{api_id})" in operation["summary"] for operation in operations)
    for operation in operations:
        assert operation["summary"].startswith("[stub]")
        assert "422" not in operation["responses"]
