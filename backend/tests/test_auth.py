"""카카오·구글 로그인, 세션, CSRF 테스트. 제공자는 가짜 서버로 대신하되 서명은 실제로 검증한다."""

import json
import time
import uuid
from collections.abc import Callable
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.auth import providers
from app.auth.models import AuthIdentity, AuthSession, User
from app.core.config import get_settings
from app.core.tokens import sign
from tests.conftest import Member

KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
ISSUER = {"kakao": "https://kauth.kakao.com", "google": "https://accounts.google.com"}


class FakeProvider:
    """인증 코드를 받으면 정해 둔 회원의 ID 토큰을 준다."""

    def __init__(self) -> None:
        self.subject = uuid.uuid4().hex
        self.email: str | None = "choco@example.com"
        self.nonce = ""
        self.claims: dict[str, Any] = {}
        self.key = KEY
        self.down = False
        self.forms: list[dict[str, list[str]]] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        if self.down:
            return httpx.Response(503)
        if request.method == "GET":
            jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(KEY.public_key()))
            return httpx.Response(200, json={"keys": [jwk | {"kid": "k1", "alg": "RS256"}]})
        self.forms.append(parse_qs(request.content.decode()))
        provider = "kakao" if "kakao" in request.url.host else "google"
        now = int(time.time())
        claims = {
            "iss": ISSUER[provider],
            "aud": f"{provider}-client",
            "sub": self.subject,
            "nonce": self.nonce,
            "iat": now,
            "exp": now + 600,
        }
        if self.email:
            claims["email"] = self.email
        token = jwt.encode(claims | self.claims, self.key, "RS256", headers={"kid": "k1"})
        return httpx.Response(200, json={"id_token": token})


@pytest.fixture
def provider(settings_env: pytest.MonkeyPatch) -> FakeProvider:
    fake = FakeProvider()
    settings_env.setattr(
        providers, "http_client", lambda: httpx.Client(transport=httpx.MockTransport(fake.handle))
    )
    settings_env.setenv("KAKAO_CLIENT_ID", "kakao-client")
    settings_env.setenv("GOOGLE_CLIENT_ID", "google-client")
    settings_env.setenv("GOOGLE_CLIENT_SECRET", "google-secret")
    get_settings.cache_clear()
    return fake


def _start(client: TestClient, fake: FakeProvider, name: str, mode: str = "login") -> str:
    response = client.get(f"/api/v1/auth/oauth/{name}/start?mode={mode}")
    assert response.status_code == 302
    query = parse_qs(urlsplit(response.headers["location"]).query)
    fake.nonce = query["nonce"][0]
    assert query["redirect_uri"] == [f"http://localhost:3000/api/v1/auth/oauth/{name}/callback"]
    return query["state"][0]


def _login(client: TestClient, fake: FakeProvider, name: str = "kakao", mode: str = "login") -> str:
    state = _start(client, fake, name, mode)
    response = client.get(f"/api/v1/auth/oauth/{name}/callback?code=abc&state={state}")
    assert response.status_code == 302
    return response.headers["location"]


def _count(db: Session, subject: str) -> int:
    return db.scalar(
        select(func.count())
        .select_from(AuthIdentity)
        .where(AuthIdentity.provider_user_id == subject)
    )


@pytest.mark.parametrize("name", ["kakao", "google"])
def test_sign_up_then_log_in(
    name: str, browser: Callable[[], TestClient], provider: FakeProvider, db: Session
):
    first = browser()
    assert _login(first, provider, name) == "/account/pets?result=signed_up"
    me = first.get("/api/v1/me").json()
    assert (me["provider"], me["provider_email"], me["pet_id"]) == (name, provider.email, None)

    second = browser()
    assert _login(second, provider, name) == "/?result=logged_in"
    assert second.get("/api/v1/me").json()["id"] == me["id"]
    assert _count(db, provider.subject) == 1
    assert ("client_secret" in provider.forms[0]) == (name == "google")


def test_same_email_is_not_merged(browser: Callable[[], TestClient], provider: FakeProvider):
    kakao, google = browser(), browser()
    _login(kakao, provider, "kakao")
    assert _login(google, provider, "google") == "/account/pets?result=signed_up"
    assert kakao.get("/api/v1/me").json()["id"] != google.get("/api/v1/me").json()["id"]


def test_sign_up_without_email(browser: Callable[[], TestClient], provider: FakeProvider):
    provider.email = None
    client = browser()
    assert _login(client, provider) == "/account/pets?result=signed_up"
    assert client.get("/api/v1/me").json()["provider_email"] is None


def test_cookies_are_protected(browser: Callable[[], TestClient], provider: FakeProvider):
    client = browser()
    state = _start(client, provider, "kakao")
    response = client.get(f"/api/v1/auth/oauth/kakao/callback?code=abc&state={state}")
    cookies = {item.split("=")[0]: item.lower() for item in response.headers.get_list("set-cookie")}
    for name in ("access_token", "refresh_token", "csrf_token"):
        assert "secure" in cookies[name] and "samesite=lax" in cookies[name]
        assert ("httponly" in cookies[name]) == (name != "csrf_token")
    assert "path=/api/v1/auth;" in cookies["refresh_token"]


@pytest.mark.parametrize(
    "broken",
    [
        {"claims": {"iss": "https://evil.example"}},
        {"claims": {"aud": "other-app"}},
        {"claims": {"exp": 1}},
        {"claims": {"nonce": "replayed"}},
        {"key": OTHER_KEY},
        {"down": True},
    ],
    ids=["issuer", "audience", "expired", "nonce", "signature", "down"],
)
def test_bad_token_makes_no_account(
    broken: dict[str, Any],
    browser: Callable[[], TestClient],
    provider: FakeProvider,
    db: Session,
):
    for name, value in broken.items():
        setattr(provider, name, value)
    client = browser()
    assert _login(client, provider) == "/login?result=provider_error"
    assert "access_token" not in client.cookies
    assert _count(db, provider.subject) == 0


def test_cancel_and_wrong_state(
    browser: Callable[[], TestClient], provider: FakeProvider, db: Session
):
    client = browser()
    callback = "/api/v1/auth/oauth/kakao/callback"
    state = _start(client, provider, "kakao")
    cancelled = client.get(f"{callback}?error=access_denied&state={state}")
    assert cancelled.headers["location"] == "/login?result=cancelled"

    _start(client, provider, "kakao")
    wrong = client.get(f"{callback}?code=abc&state=wrong")
    assert wrong.headers["location"] == "/login?result=provider_error"
    without_cookie = browser().get(f"{callback}?code=abc&state={state}")
    assert without_cookie.headers["location"] == "/login?result=provider_error"
    assert not provider.forms and _count(db, provider.subject) == 0


def test_start_without_client_id(browser: Callable[[], TestClient]):
    response = browser().get("/api/v1/auth/oauth/kakao/start")
    assert response.headers["location"] == "/login?result=provider_error"


def test_reauth_needs_same_account(browser: Callable[[], TestClient], provider: FakeProvider):
    client = browser()
    assert client.get("/api/v1/auth/oauth/kakao/start?mode=reauth").status_code == 401
    _login(client, provider)
    assert _login(client, provider, mode="reauth") == "/account?result=reauthenticated"
    provider.subject = uuid.uuid4().hex
    assert _login(client, provider, mode="reauth") == "/account?result=provider_error"
    google = client.get("/api/v1/auth/oauth/google/start?mode=reauth")
    assert google.headers["location"] == "/account?result=provider_error"


# --- 세션 ---


def _refresh(client: TestClient) -> httpx.Response:
    headers = {"X-CSRF-Token": client.cookies.get("csrf_token", "")}
    return client.post("/api/v1/auth/refresh", headers=headers)


def test_login_is_required(browser: Callable[[], TestClient]):
    client = browser()
    assert client.get("/api/v1/me").json()["error"]["code"] == "unauthorized"
    assert client.get("/api/v1/pets").status_code == 401
    assert _refresh(client).status_code == 401
    client.cookies.set("access_token", "broken")
    assert client.get("/api/v1/me").json()["error"]["code"] == "unauthorized"


def test_expired_token_can_be_refreshed(member: Member):
    from datetime import timedelta

    client = member.client
    claims = {"sub": member.get("/me").json()["id"], "sid": str(uuid.uuid4())}
    good = client.cookies["access_token"]
    client.cookies.delete("access_token")
    client.cookies.set("access_token", sign("access", claims, timedelta(seconds=-1)))
    assert member.get("/me").json()["error"]["code"] == "token_expired"
    client.cookies.delete("access_token")
    assert _refresh(client).status_code == 204
    assert client.cookies["access_token"] != good or member.get("/me").status_code == 200
    assert member.get("/me").status_code == 200


def test_token_for_other_purpose_is_rejected(member: Member):
    from datetime import timedelta

    me = member.get("/me").json()["id"]
    member.client.cookies.delete("access_token")
    member.client.cookies.set("access_token", sign("reauth", {"sub": me}, timedelta(minutes=1)))
    assert member.get("/me").json()["error"]["code"] == "unauthorized"


def test_reused_refresh_token_ends_session(member: Member, browser: Callable[[], TestClient]):
    client = member.client
    stolen = {
        "refresh_token": client.cookies["refresh_token"],
        "csrf_token": client.cookies["csrf_token"],
    }
    assert _refresh(client).status_code == 204
    thief = browser()
    for name, value in stolen.items():
        thief.cookies.set(name, value)
    assert _refresh(thief).status_code == 401
    assert member.get("/me").status_code == 401
    assert _refresh(client).status_code == 401


def test_csrf_is_required(member: Member):
    for headers in ({}, {"X-CSRF-Token": "wrong"}):
        for path in ("/api/v1/conversations", "/api/v1/auth/logout", "/api/v1/auth/refresh"):
            response = member.client.post(path, headers=headers)
            assert (response.status_code, response.json()["error"]["code"]) == (403, "csrf_failed")


def test_logout_ends_session(member: Member, browser: Callable[[], TestClient]):
    copied = browser()
    copied.cookies.set("access_token", member.client.cookies["access_token"])
    assert copied.get("/api/v1/me").status_code == 200
    assert member.post("/auth/logout").status_code == 204
    assert "access_token" not in member.client.cookies
    assert copied.get("/api/v1/me").status_code == 401


def test_only_hash_is_stored(member: Member, db: Session):
    token = member.client.cookies["refresh_token"]
    assert db.scalar(select(AuthSession).where(AuthSession.refresh_token_hash == token)) is None


def test_deleting_user_is_blocked(member: Member, db: Session):
    db.execute(
        update(User).where(User.id == member.get("/me").json()["id"]).values(status="deleting")
    )
    db.commit()
    assert member.get("/me").status_code == 401
    assert _refresh(member.client).status_code == 401


def test_dev_login_is_off_by_default(browser: Callable[[], TestClient]):
    response = browser().post("/api/v1/auth/dev-login", json={})
    assert response.status_code == 404
    assert "/api/v1/auth/dev-login" not in browser().get("/openapi.json").json()["paths"]
