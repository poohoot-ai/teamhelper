"""서버가 서명하는 짧은 토큰(JWT). 용도가 다른 토큰은 서로 바꿔 쓸 수 없다."""

from datetime import UTC, datetime, timedelta
from typing import Any, Literal

import jwt

from app.core.config import get_settings

Purpose = Literal["access", "oauth_state", "reauth"]


def _key() -> str:
    return get_settings().auth_secret.get_secret_value()


def sign(purpose: Purpose, claims: dict[str, Any], lifetime: timedelta) -> str:
    now = datetime.now(UTC)
    payload = {**claims, "aud": purpose, "iat": now, "exp": now + lifetime}
    return jwt.encode(payload, _key(), algorithm="HS256")


def verify(purpose: Purpose, token: str) -> dict[str, Any]:
    """만료되면 jwt.ExpiredSignatureError, 그 밖의 문제는 jwt.InvalidTokenError를 낸다."""
    return jwt.decode(
        token,
        _key(),
        algorithms=["HS256"],
        audience=purpose,
        options={"require": ["exp", "iat", "aud"]},
    )
