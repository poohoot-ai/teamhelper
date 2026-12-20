"""아직 구현하지 않은 API 표시. 2단계부터 실제 코드로 바꾸면 stub 관련 줄을 지운다.

stub은 로그인, 주인, CSRF를 검사하지 않는다. 설계서의 예시만 돌려주고 DB를 읽거나 쓰지 않는다.
"""

from typing import Any


def stub_summary(api_id: str, name: str) -> str:
    return f"[stub] {name} ({api_id})"


def example(value: Any) -> dict[str, Any]:
    """OpenAPI 성공 응답에 설계서 예시를 붙인다."""
    return {"content": {"application/json": {"example": value}}}
