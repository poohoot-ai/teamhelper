"""로그인, CSRF, 소유자 검사 (API 설계서 2.3, 2.4, NFR-001, NFR-004).

라우터는 CurrentUser 또는 OwnedPet을 인자로 받기만 하면 된다.
다른 회원의 기록은 403이 아니라 404로 응답해 기록이 있다는 사실도 알리지 않는다.
"""

import hmac
import uuid
from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.models import AuthSession, User
from app.core.db import SessionDep
from app.core.errors import ApiError
from app.core.tokens import verify
from app.pets.models import Pet

ACCESS_COOKIE = "access_token"
REFRESH_COOKIE = "refresh_token"
CSRF_COOKIE = "csrf_token"
CSRF_HEADER = "X-CSRF-Token"
_SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


@dataclass(frozen=True)
class Login:
    user: User
    session_id: uuid.UUID


def check_csrf(request: Request) -> None:
    cookie = request.cookies.get(CSRF_COOKIE, "")
    header = request.headers.get(CSRF_HEADER, "")
    if not cookie or not hmac.compare_digest(cookie.encode(), header.encode()):
        raise ApiError("csrf_failed")


def authenticate(request: Request, session: Session) -> Login:
    token = request.cookies.get(ACCESS_COOKIE)
    if not token:
        raise ApiError("unauthorized")
    try:
        claims = verify("access", token)
        user_id, session_id = uuid.UUID(claims["sub"]), uuid.UUID(claims["sid"])
    except jwt.ExpiredSignatureError as exc:
        raise ApiError("token_expired") from exc
    except (jwt.InvalidTokenError, KeyError, ValueError) as exc:
        raise ApiError("unauthorized") from exc

    # 로그아웃하거나 탈퇴 처리 중이면 남은 액세스 토큰도 바로 막는다.
    user = session.scalar(
        select(User)
        .join(AuthSession, AuthSession.user_id == User.id)
        .where(
            User.id == user_id,
            User.status == "active",
            AuthSession.id == session_id,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > func.now(),
        )
    )
    if user is None:
        raise ApiError("unauthorized")
    return Login(user, session_id)


def get_login(request: Request, session: SessionDep) -> Login:
    login = authenticate(request, session)
    if request.method not in _SAFE_METHODS:
        check_csrf(request)
    return login


CurrentLogin = Annotated[Login, Depends(get_login)]


def get_current_user(login: CurrentLogin) -> User:
    return login.user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_owned_pet(pet_id: uuid.UUID, user: CurrentUser, session: SessionDep) -> Pet:
    pet = session.scalar(select(Pet).where(Pet.id == pet_id, Pet.user_id == user.id))
    if pet is None:
        raise ApiError("not_found")
    return pet


OwnedPet = Annotated[Pet, Depends(get_owned_pet)]
