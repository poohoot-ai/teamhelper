"""OpenAPI 계약 확인. 모든 API가 실제 코드로 바뀌어 stub은 남아 있지 않다."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app, follow_redirects=False)


def test_openapi_matches_contract():
    schema = client.get("/openapi.json").json()
    base = "/api/v1/notifications/medication"
    medication = {
        (path, method) for path, methods in schema["paths"].items()
        if path == base or path.startswith(base + "/")
        for method in methods
    }
    assert medication == {(base, "get"), (base + "/{id}/read", "patch"), (base + "/{id}", "delete")}
    operations = [
        operation
        for path, methods in schema["paths"].items()
        if path.startswith("/api/v1")
        for method, operation in methods.items()
        if (path, method) not in medication
    ]
    expected = {"003", "004", "005", "006", "007", "016", "017", "020", "024", "025"}
    expected |= {"032", "035", "043", "046", "075", "083", "085", "086", "087", "092", "093"}
    expected |= {"094", "049", "052", "053", "054", "055", "056", "095"}
    assert len(operations) == len(expected)
    for api_id in expected:
        assert any(f"(API-{api_id})" in operation["summary"] for operation in operations)
    for operation in operations + [schema["paths"][p][m] for p, m in medication]:
        assert not operation["summary"].startswith("[stub]")
        assert "422" not in operation["responses"]
