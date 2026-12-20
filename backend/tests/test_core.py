"""공통 오류 형식, 요청 ID, 로그 테스트."""

import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.ai.errors import AiTimeoutError, AiUnavailableError
from app.core.errors import ApiError, register_error_handlers
from app.core.ids import uuid7
from app.core.request_log import RequestLogMiddleware
from app.main import app

client = TestClient(app)
CONVERSATION = "/api/v1/conversations/0193a1b2-0031-7000-8000-000000000031/messages"


def _failing_client(error: Exception) -> TestClient:
    failing = FastAPI()
    failing.add_middleware(RequestLogMiddleware)
    register_error_handlers(failing)

    @failing.get("/fail")
    def fail() -> None:
        raise error

    return TestClient(failing)


def test_validation_error_is_400_in_common_format():
    response = client.post(
        "/api/v1/pets",
        headers={"Idempotency-Key": str(uuid7())},
        json={"name": " ", "species": "bird", "age_unit": "year"},
    )
    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert {detail["field"] for detail in error["details"]} == {"name", "species", "age_value"}
    assert error["request_id"] == response.headers["X-Request-ID"]
    assert "bird" not in response.text


def test_idempotency_key_is_required():
    response = client.post(
        "/api/v1/pets",
        json={"name": "초코", "species": "dog", "age_value": 3, "age_unit": "year"},
    )
    assert response.status_code == 400
    assert response.json()["error"]["details"][0]["field"] == "Idempotency-Key"


def test_broken_json_is_400():
    response = client.post(
        CONVERSATION,
        headers={"Idempotency-Key": str(uuid7()), "Content-Type": "application/json"},
        content="{",
    )
    assert response.status_code == 400
    assert response.json()["error"]["details"][0]["field"] == "body"


def test_unknown_path_is_not_found():
    response = client.get("/api/v1/nothing")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_request_id_is_kept_only_when_safe():
    assert (
        client.get("/health", headers={"X-Request-ID": "abc-1"}).headers["X-Request-ID"] == "abc-1"
    )
    made = client.get("/health", headers={"X-Request-ID": "bad id\\n"}).headers["X-Request-ID"]
    assert made.startswith("req_")


@pytest.mark.parametrize(
    ("error", "status", "code"),
    [
        (ApiError("pet_required"), 409, "pet_required"),
        (AiUnavailableError(), 503, "ai_unavailable"),
        (AiTimeoutError(), 504, "ai_timeout"),
        (RuntimeError("보호자 메모"), 500, "internal_error"),
    ],
)
def test_errors_use_common_format(
    error: Exception, status: int, code: str, caplog: pytest.LogCaptureFixture
):
    with caplog.at_level(logging.INFO, logger="crumbie"):
        response = _failing_client(error).get("/fail")
    assert response.status_code == status
    assert response.json()["error"]["code"] == code
    assert response.json()["error"]["request_id"] == response.headers["X-Request-ID"]
    assert "보호자 메모" not in response.text
    assert "보호자 메모" not in caplog.text


def test_log_has_no_query_or_body(caplog: pytest.LogCaptureFixture):
    with caplog.at_level(logging.INFO, logger="crumbie"):
        client.get(
            "/api/v1/auth/oauth/kakao/callback?code=secret-code&state=secret-state",
            follow_redirects=False,
        )
        client.post(
            CONVERSATION,
            headers={"Idempotency-Key": str(uuid7())},
            json={"content": "기침을 했어", "input_source": "text"},
        )
    assert "/api/v1/auth/oauth/kakao/callback" in caplog.text
    assert "secret" not in caplog.text
    assert "기침" not in caplog.text


def test_uuid7_is_ordered():
    ids = [uuid7() for _ in range(3)]
    assert {item.version for item in ids} == {7}
    assert {item.variant for item in ids} == {"specified in RFC 4122"}
    assert [item.int >> 80 for item in ids] == sorted(item.int >> 80 for item in ids)
