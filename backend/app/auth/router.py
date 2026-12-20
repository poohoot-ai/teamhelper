"""계정·인증 API (API-003~007)."""

from typing import Annotated

from fastapi import APIRouter, Query
from fastapi.responses import RedirectResponse

from app.auth.examples import ME
from app.auth.schemas import Me, OAuthMode, Provider
from app.core.errors import error_responses
from app.core.stub import example, stub_summary

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
me_router = APIRouter(prefix="/api/v1/me", tags=["auth"])


@router.post(
    "/refresh",
    status_code=204,
    summary=stub_summary("API-003", "로그인 연장"),
    responses=error_responses("unauthorized", "csrf_failed", access="PUBLIC"),
)
def refresh() -> None:
    return None


@router.post(
    "/logout",
    status_code=204,
    summary=stub_summary("API-004", "로그아웃"),
    responses=error_responses(access="USER", writes=True),
)
def logout() -> None:
    return None


@router.get(
    "/oauth/{provider}/start",
    status_code=302,
    response_class=RedirectResponse,
    summary=stub_summary("API-005", "소셜 인증 시작"),
    responses=error_responses("unauthorized", access="PUBLIC"),
)
def start_oauth(provider: Provider, mode: Annotated[OAuthMode, Query()] = "login") -> str:
    # stub: 제공자 화면을 거치지 않고 바로 결과 처리로 보낸다.
    return f"/api/v1/auth/oauth/{provider}/callback?code=stub&state=stub"


@router.get(
    "/oauth/{provider}/callback",
    status_code=302,
    response_class=RedirectResponse,
    summary=stub_summary("API-006", "소셜 인증 결과 처리"),
    responses=error_responses(access="PUBLIC"),
)
def finish_oauth(
    provider: Provider,
    state: Annotated[str, Query(description="시작할 때 만든 위조 확인 값")],
    code: Annotated[str | None, Query(description="성공 시 제공자가 준 인증 코드")] = None,
    error: Annotated[str | None, Query(description="취소·실패 시 제공자가 준 오류")] = None,
) -> str:
    # stub: 세션을 만들지 않는다. 화면이 result 값을 처리하는지만 확인할 수 있다.
    return f"/login?result={'logged_in' if code and not error else 'cancelled'}"


@me_router.get(
    "",
    response_model=Me,
    summary=stub_summary("API-007", "내 계정 조회"),
    responses={200: example(ME), **error_responses(access="USER")},
)
def read_me() -> Me:
    return Me.model_validate(ME)
