"""로그인 쿠키 (API 설계서 2.3)."""

import secrets
from datetime import timedelta

from fastapi import Response

from app.auth.service import SESSION_LIFETIME, IssuedTokens
from app.core.security import ACCESS_COOKIE, CSRF_COOKIE, REFRESH_COOKIE

STATE_COOKIE = "oauth_state"
REAUTH_COOKIE = "reauth_token"
STATE_LIFETIME = timedelta(minutes=10)
REAUTH_LIFETIME = timedelta(minutes=5)

_AUTH_PATH = "/api/v1/auth"
_STATE_PATH = "/api/v1/auth/oauth"
_ME_PATH = "/api/v1/me"


def _set(
    response: Response,
    name: str,
    value: str,
    lifetime: timedelta,
    path: str,
    readable: bool = False,
) -> None:
    response.set_cookie(
        name,
        value,
        max_age=int(lifetime.total_seconds()),
        path=path,
        secure=True,
        httponly=not readable,
        samesite="lax",
    )


def set_login(response: Response, tokens: IssuedTokens, csrf_token: str | None = None) -> None:
    # 액세스 토큰은 15분 뒤 만료되지만 쿠키는 남겨 둔다. 쿠키까지 사라지면 서버가
    # token_expired 대신 unauthorized를 주어 화면이 로그인을 연장하지 못한다.
    _set(response, ACCESS_COOKIE, tokens.access, SESSION_LIFETIME, "/")
    _set(response, REFRESH_COOKIE, tokens.refresh, SESSION_LIFETIME, _AUTH_PATH)
    csrf_token = csrf_token or secrets.token_urlsafe(32)
    _set(response, CSRF_COOKIE, csrf_token, SESSION_LIFETIME, "/", readable=True)


def clear_login(response: Response) -> None:
    for name, path in (
        (ACCESS_COOKIE, "/"),
        (REFRESH_COOKIE, _AUTH_PATH),
        (CSRF_COOKIE, "/"),
        (REAUTH_COOKIE, _ME_PATH),
    ):
        response.delete_cookie(name, path=path, secure=True, samesite="lax")


def set_state(response: Response, token: str) -> None:
    _set(response, STATE_COOKIE, token, STATE_LIFETIME, _STATE_PATH)


def clear_state(response: Response) -> None:
    response.delete_cookie(
        STATE_COOKIE, path=_STATE_PATH, secure=True, httponly=True, samesite="lax"
    )


def set_reauth(response: Response, token: str) -> None:
    _set(response, REAUTH_COOKIE, token, REAUTH_LIFETIME, _ME_PATH)
