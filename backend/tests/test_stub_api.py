"""시연용 API 주소와 입력 검사. 응답은 설계서 예시(stub)이다."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.ids import uuid7
from app.health import examples as health
from app.main import app

client = TestClient(app, follow_redirects=False)

ID = "0193a1b2-0001-7000-8000-000000000001"
PET = f"/api/v1/pets/{ID}"
DOCUMENT = f"{PET}/medical-documents/{ID}"
IMAGE = ("a.jpg", b"image", "image/jpeg")
MANUAL_VISIT = health.MEDICAL_VISIT | {"entry_method": "manual"}

# (API ID, 메서드, 경로, 요청, 상태 코드, 응답)
CASES: list[tuple[str, str, str, dict[str, Any], int, Any]] = [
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


VISIT = health.MEDICAL_APPROVAL


@pytest.mark.parametrize(
    ("method", "path", "request_", "field"),
    [
        ("POST", f"{DOCUMENT}/approval", {"json": VISIT | {"activity_id": None}}, "activity_id"),
        ("POST", f"{DOCUMENT}/approval", {"json": VISIT | {"weight_kg": 151}}, "weight_kg"),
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


def test_openapi_matches_contract():
    schema = client.get("/openapi.json").json()
    operations = [
        operation
        for path, methods in schema["paths"].items()
        if path.startswith("/api/v1")
        for operation in methods.values()
    ]
    stubs = {case[0] for case in CASES}
    done = {"003", "004", "005", "006", "007", "016", "017", "020", "024", "025"}
    done |= {"032", "035", "043", "046", "075", "083", "085", "086", "087", "092", "093", "094"}
    expected = stubs | done
    assert len(operations) == len(expected)
    for api_id in expected:
        assert any(f"(API-{api_id})" in operation["summary"] for operation in operations)
    for operation in operations:
        is_stub = any(f"(API-{api_id})" in operation["summary"] for api_id in stubs)
        assert operation["summary"].startswith("[stub]") == is_stub
        assert "422" not in operation["responses"]
