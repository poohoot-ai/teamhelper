"""카카오·구글 로그인(OpenID Connect).

인증 코드를 서버에서 ID 토큰으로 바꾸고 서명, 발급자, 대상, 만료, nonce를 검증한다(NFR-006).
제공자의 토큰은 회원 확인에만 쓰고 저장하지 않는다.
카카오는 개발자 콘솔에서 'OpenID Connect'를 켜야 ID 토큰을 준다.
"""

import hmac
from dataclasses import dataclass
from urllib.parse import urlencode

import httpx
import jwt

from app.auth.schemas import Provider
from app.core.config import get_settings


class ProviderError(Exception):
    """설정이 없거나, 제공자 장애이거나, 인증 결과가 올바르지 않음."""


@dataclass(frozen=True)
class SocialProfile:
    provider: Provider
    provider_user_id: str
    email: str | None


@dataclass(frozen=True)
class _Endpoints:
    authorize_url: str
    token_url: str
    jwks_url: str
    issuers: tuple[str, ...]
    scope: str | None
    reauth_prompt: str


_ENDPOINTS: dict[Provider, _Endpoints] = {
    "kakao": _Endpoints(
        authorize_url="https://kauth.kakao.com/oauth/authorize",
        token_url="https://kauth.kakao.com/oauth/token",
        jwks_url="https://kauth.kakao.com/.well-known/jwks.json",
        issuers=("https://kauth.kakao.com",),
        # scope를 빼면 콘솔에 설정한 동의 항목을 쓴다. 이메일을 주지 않아도 가입할 수 있다.
        scope=None,
        reauth_prompt="login",
    ),
    "google": _Endpoints(
        authorize_url="https://accounts.google.com/o/oauth2/v2/auth",
        token_url="https://oauth2.googleapis.com/token",
        jwks_url="https://www.googleapis.com/oauth2/v3/certs",
        issuers=("https://accounts.google.com", "accounts.google.com"),
        scope="openid email",
        reauth_prompt="select_account",
    ),
}


def http_client() -> httpx.Client:
    return httpx.Client(timeout=5)


def _credentials(provider: Provider) -> tuple[str, str | None]:
    settings = get_settings()
    if provider == "kakao":
        client_id, secret = settings.kakao_client_id, settings.kakao_client_secret
    else:
        client_id, secret = settings.google_client_id, settings.google_client_secret
    if not client_id:
        raise ProviderError("client id is not set")
    return client_id, secret.get_secret_value() if secret else None


def redirect_uri(provider: Provider) -> str:
    base = get_settings().app_base_url.rstrip("/")
    return f"{base}/api/v1/auth/oauth/{provider}/callback"


def authorize_url(provider: Provider, state: str, nonce: str, reauth: bool) -> str:
    endpoints = _ENDPOINTS[provider]
    client_id, _ = _credentials(provider)
    query = {
        "response_type": "code",
        "client_id": client_id,
        "redirect_uri": redirect_uri(provider),
        "state": state,
        "nonce": nonce,
    }
    if endpoints.scope:
        query["scope"] = endpoints.scope
    if reauth:
        query["prompt"] = endpoints.reauth_prompt
    return f"{endpoints.authorize_url}?{urlencode(query)}"


def fetch_profile(provider: Provider, code: str, nonce: str) -> SocialProfile:
    endpoints = _ENDPOINTS[provider]
    client_id, client_secret = _credentials(provider)
    form = {
        "grant_type": "authorization_code",
        "client_id": client_id,
        "redirect_uri": redirect_uri(provider),
        "code": code,
    }
    if client_secret:
        form["client_secret"] = client_secret
    try:
        with http_client() as client:
            id_token = (
                client.post(endpoints.token_url, data=form).raise_for_status().json()["id_token"]
            )
            jwks = client.get(endpoints.jwks_url).raise_for_status().json()
        key = jwt.PyJWKSet.from_dict(jwks)[jwt.get_unverified_header(id_token)["kid"]]
        claims = jwt.decode(
            id_token,
            key,
            algorithms=["RS256"],
            audience=client_id,
            issuer=endpoints.issuers,
            leeway=60,
            options={"require": ["iss", "aud", "exp", "iat", "sub"]},
        )
    except (httpx.HTTPError, jwt.PyJWTError, KeyError, TypeError, ValueError) as exc:
        # 원래 오류 문구에는 토큰이 섞일 수 있어 종류만 남긴다.
        raise ProviderError(type(exc).__name__) from None
    if not hmac.compare_digest(str(claims.get("nonce", "")).encode(), nonce.encode()):
        raise ProviderError("nonce mismatch")
    subject = str(claims["sub"])
    if not 1 <= len(subject) <= 255:
        raise ProviderError("invalid subject")
    email = claims.get("email")
    return SocialProfile(
        provider=provider,
        provider_user_id=subject,
        email=email if isinstance(email, str) and len(email) <= 254 else None,
    )
