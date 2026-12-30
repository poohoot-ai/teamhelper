"""OpenAPI 계약 확인. 모든 API가 실제 코드로 바뀌어 stub은 남아 있지 않다."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app, follow_redirects=False)


def test_openapi_matches_contract():
    schema = client.get("/openapi.json").json()
    operations = [
        operation
        for path, methods in schema["paths"].items()
        if path.startswith("/api/v1")
        for operation in methods.values()
    ]
    expected = {"003", "004", "005", "006", "007", "016", "017", "018", "020", "024", "025"}
    expected |= {"032", "035", "043", "046", "075", "083", "085", "086", "087", "092", "093"}
    expected |= {"019", "028", "029", "030", "031", "070", "071", "072", "073", "074", "089"}
    expected |= {"094", "049", "052", "053", "054", "055", "056", "095"}
    expected |= {"041", "042", "044", "045", "047", "048", "050", "051"}
    expected |= {"033", "034", "036", "037", "038", "039", "084"}
    assert len(operations) == len(expected)
    for api_id in expected:
        assert any(f"(API-{api_id})" in operation["summary"] for operation in operations)
    for operation in operations:
        assert not operation["summary"].startswith("[stub]")
        assert "422" not in operation["responses"]
