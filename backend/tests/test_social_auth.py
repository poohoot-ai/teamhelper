"""간편로그인 완료 조건 테스트 (#109, FR-001·005·006, NFR-001·002·004·006).

기본 흐름은 test_auth.py에 있고, 여기서는 위조 차단, 계정 분리, 접근 차단을 확인한다.
DB가 필요 없는 테스트는 CI에서도 실행된다.
"""

import base64
import json
import logging
import time
import uuid
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import httpx
import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect
from sqlalchemy.orm import Session

from app.auth.providers import ProviderError, SocialProfile, fetch_profile
from app.auth.schemas import Provider
from app.auth.service import sign_in
from app.core.db import get_session
from app.main import app
from tests.conftest import Member
from tests.test_auth import ISSUER, OTHER_KEY, FakeProvider, _count, _login, _start, provider

__all__ = ["provider"]

PROVIDERS: tuple[Provider, ...] = ("kakao", "google")
# 로그인 전에 쓰는 주소. 여기에 없는 API는 모두 로그인을 요구해야 한다.
PUBLIC = {
    ("GET", "/api/v1/auth/oauth/{provider}/start"),
    ("GET", "/api/v1/auth/oauth/{provider}/callback"),
}


def _other(name: str) -> str:
    return "google" if name == "kakao" else "kakao"


def _operations() -> list[tuple[str, str]]:
    return [
        (method.upper(), path)
        for path, methods in app.openapi()["paths"].items()
        if path.startswith("/api/v1")
        for method in methods
    ]


def _fill(path: str, **values: str) -> str:
    """주소의 {이름} 자리를 채운다. 정하지 않은 자리에는 없는 ID를 넣는다."""
    parts = [
        values.get(part[1:-1], str(uuid.uuid4())) if part.startswith("{") else part
        for part in path.split("/")
    ]
    return "/".join(parts)


# --- 제공자 토큰 검증 (DB 없이 실행) ---


@pytest.mark.parametrize("name", PROVIDERS)
def test_valid_token_gives_profile(name: Provider, provider: FakeProvider):
    provider.nonce = "n1"
    expected = SocialProfile(name, provider.subject, provider.email)
    assert fetch_profile(name, "code", "n1") == expected
    provider.email = None
    assert fetch_profile(name, "code", "n1").email is None


@pytest.mark.parametrize("name", PROVIDERS)
@pytest.mark.parametrize(
    "broken",
    [
        {"claims": {"iss": "https://evil.example"}},
        {"claims": {"aud": "other-app"}},
        {"claims": {"exp": 1}},
        {"claims": {"nonce": "replayed"}},
        {"claims": {"sub": ""}},
        {"key": OTHER_KEY},
        {"down": True},
    ],
    ids=["issuer", "audience", "expired", "nonce", "subject", "signature", "down"],
)
def test_bad_token_is_refused(name: Provider, broken: dict[str, Any], provider: FakeProvider):
    provider.nonce = "n1"
    for field, value in broken.items():
        setattr(provider, field, value)
    with pytest.raises(ProviderError):
        fetch_profile(name, "code", "n1")


@pytest.mark.parametrize("name", PROVIDERS)
def test_token_of_other_provider_is_refused(name: Provider, provider: FakeProvider):
    """서명이 맞아도 다른 제공자가 다른 앱에 준 토큰은 쓸 수 없다."""
    provider.nonce = "n1"
    for claims in (
        {"iss": ISSUER[_other(name)], "aud": f"{_other(name)}-client"},
        {"iss": ISSUER[_other(name)]},
        {"aud": f"{_other(name)}-client"},
    ):
        provider.claims = claims
        with pytest.raises(ProviderError):
            fetch_profile(name, "code", "n1")


@pytest.mark.parametrize("algorithm", ["none", "HS256"])
def test_unsigned_or_weak_token_is_refused(
    algorithm: str, provider: FakeProvider, monkeypatch: pytest.MonkeyPatch
):
    now = int(time.time())
    claims = {"iss": ISSUER["google"], "aud": "google-client", "sub": "victim", "nonce": "n1"}
    secret = "" if algorithm == "none" else "attacker-secret-attacker-secret-1234"
    forged = jwt.encode(
        claims | {"iat": now, "exp": now + 600}, secret, algorithm, headers={"kid": "k1"}
    )
    real = provider.handle

    def handle(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return real(request)
        return httpx.Response(200, json={"id_token": forged})

    monkeypatch.setattr(
        "app.auth.providers.http_client",
        lambda: httpx.Client(transport=httpx.MockTransport(handle)),
    )
    with pytest.raises(ProviderError):
        fetch_profile("google", "code", "n1")


# --- 비로그인 접근 차단 (DB 없이 실행) ---


@pytest.fixture
def stranger() -> Iterator[TestClient]:
    """로그인하지 않은 브라우저. DB를 읽기 전에 막혀야 하므로 DB를 주지 않는다."""
    app.dependency_overrides[get_session] = lambda: None
    yield TestClient(app, base_url="https://testserver", follow_redirects=False)
    app.dependency_overrides.pop(get_session)


def test_every_api_needs_login(stranger: TestClient):
    operations = _operations()
    assert set(operations) >= PUBLIC
    for method, path in operations:
        if (method, path) in PUBLIC:
            continue
        response = stranger.request(method, _fill(path))
        assert response.status_code == 401, f"{method} {path}"
        assert response.json()["error"]["code"] == "unauthorized", f"{method} {path}"


def test_no_password_or_account_linking():
    schema = json.dumps(app.openapi()).lower()
    assert "password" not in schema
    auth = {path for _, path in _operations() if path.startswith("/api/v1/auth")}
    assert auth == {
        "/api/v1/auth/refresh",
        "/api/v1/auth/logout",
        "/api/v1/auth/oauth/{provider}/start",
        "/api/v1/auth/oauth/{provider}/callback",
    }


# --- 가입, 재로그인, 취소 ---


@pytest.mark.parametrize("name", PROVIDERS)
def test_cancel_makes_no_account(
    name: str, browser: Callable[[], TestClient], provider: FakeProvider, db: Session
):
    client = browser()
    state = _start(client, provider, name)
    callback = f"/api/v1/auth/oauth/{name}/callback"
    cancelled = client.get(f"{callback}?error=access_denied&state={state}")
    assert cancelled.headers["location"] == "/login?result=cancelled"
    assert "access_token" not in client.cookies
    # 취소한 뒤에는 같은 state로 이어서 로그인할 수 없다.
    reused = client.get(f"{callback}?code=abc&state={state}")
    assert reused.headers["location"] == "/login?result=provider_error"
    assert not provider.forms and _count(db, provider.subject) == 0
    assert _login(client, provider, name) == "/account/pets?result=signed_up"


def test_log_in_again_without_email(browser: Callable[[], TestClient], provider: FakeProvider):
    provider.email = None
    first, second = browser(), browser()
    assert _login(first, provider) == "/account/pets?result=signed_up"
    assert _login(second, provider) == "/?result=logged_in"
    assert first.get("/api/v1/me").json() == second.get("/api/v1/me").json()


def test_state_of_other_provider_is_refused(
    browser: Callable[[], TestClient], provider: FakeProvider, db: Session
):
    client = browser()
    state = _start(client, provider, "kakao")
    response = client.get(f"/api/v1/auth/oauth/google/callback?code=abc&state={state}")
    assert response.headers["location"] == "/login?result=provider_error"
    assert not provider.forms and _count(db, provider.subject) == 0


def test_first_login_twice_at_once_makes_one_account(
    member: Member, provider: FakeProvider, db: Session
):
    profile = SocialProfile("google", provider.subject, provider.email)

    def run(_: int) -> bool:
        with Session(db.get_bind()) as session:
            return sign_in(session, profile)[1]

    with ThreadPoolExecutor(5) as pool:
        created = list(pool.map(run, range(5)))
    assert sorted(created) == [False] * 4 + [True]
    assert _count(db, provider.subject) == 1


# --- 계정 분리 ---


def test_same_email_and_id_do_not_share_records(
    browser: Callable[[], TestClient], provider: FakeProvider
):
    """이메일은 물론 제공자 회원 ID까지 같아도 카카오와 구글은 다른 회원이다."""
    kakao, google = (Member(browser()) for _ in PROVIDERS)
    for member, name in zip((kakao, google), PROVIDERS, strict=True):
        assert _login(member.client, provider, name) == "/account/pets?result=signed_up"
    assert kakao.get("/me").json()["provider_email"] == google.get("/me").json()["provider_email"]

    pet = {"name": "초코", "species": "dog", "age_value": 3, "age_unit": "year"}
    pet_id = kakao.post("/pets", pet).json()["id"]
    assert google.get("/me").json()["pet_id"] is None
    assert google.get("/pets").json()["items"] == []
    assert google.get(f"/pets/{pet_id}/feed").status_code == 404


def test_every_pet_api_hides_other_members_pet(member: Member, new_member: Callable[..., Member]):
    other = new_member()
    checked = [(method, path) for method, path in _operations() if "{pet_id}" in path]
    assert checked
    for method, path in checked:
        url = _fill(path, pet_id=member.pet_id).removeprefix("/api/v1")
        response = other.send(method, url)
        assert response.status_code == 404, f"{method} {path}"
        assert response.json()["error"]["code"] == "not_found", f"{method} {path}"


# --- 비밀정보 ---


def test_secrets_are_not_logged(
    browser: Callable[[], TestClient],
    provider: FakeProvider,
    caplog: pytest.LogCaptureFixture,
):
    client = browser()
    with caplog.at_level(logging.DEBUG):
        _login(client, provider, "google")
        client.get("/api/v1/me")
        provider.key = OTHER_KEY
        assert _login(browser(), provider, "google") == "/login?result=provider_error"
    assert "google login failed" in caplog.text
    logged = "\n".join(r.getMessage() for r in caplog.records if r.name.startswith("crumbie"))
    payload = base64.urlsafe_b64encode(b'{"alg"').decode()[:8]  # 모든 JWT의 앞부분
    secrets = [
        client.cookies["access_token"],
        client.cookies["refresh_token"],
        client.cookies["csrf_token"],
        provider.forms[0]["client_secret"][0],
        provider.subject,
        provider.nonce,
        payload,
    ]
    assert [value for value in secrets if value in logged] == []


def test_no_password_is_stored(db: Session):
    inspector = inspect(db.get_bind())
    columns = {
        f"{table}.{column['name']}"
        for table in inspector.get_table_names()
        for column in inspector.get_columns(table)
    }
    assert "auth_identities.provider_user_id" in columns
    assert not [name for name in columns if "password" in name]
