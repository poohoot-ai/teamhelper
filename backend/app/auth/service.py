"""가입, 로그인 세션, 내 계정."""

import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.models import AuthIdentity, AuthSession, User
from app.auth.providers import SocialProfile
from app.auth.schemas import Me
from app.core.errors import ApiError
from app.core.tokens import sign
from app.pets.models import Pet

ACCESS_LIFETIME = timedelta(minutes=15)
SESSION_LIFETIME = timedelta(days=14)


@dataclass(frozen=True)
class IssuedTokens:
    access: str
    refresh: str


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _access_token(user_id: uuid.UUID, session_id: uuid.UUID) -> str:
    return sign("access", {"sub": str(user_id), "sid": str(session_id)}, ACCESS_LIFETIME)


def _find_identity(session: Session, profile: SocialProfile) -> AuthIdentity | None:
    return session.scalar(
        select(AuthIdentity).where(
            AuthIdentity.provider == profile.provider,
            AuthIdentity.provider_user_id == profile.provider_user_id,
        )
    )


def sign_in(session: Session, profile: SocialProfile) -> tuple[IssuedTokens, bool]:
    """로그인하고, 처음 보는 소셜 계정이면 가입시킨다. 두 번째 값은 새로 가입했는지이다.

    회원은 (제공자, 제공자 회원 ID)로만 찾는다. 이메일이 같아도 합치지 않는다.
    """
    identity = _find_identity(session, profile)
    is_new = identity is None
    if identity is None:
        user = User()
        session.add(user)
        try:
            session.flush()
            identity = AuthIdentity(
                user_id=user.id,
                provider=profile.provider,
                provider_user_id=profile.provider_user_id,
                email=profile.email,
            )
            session.add(identity)
            session.flush()
        except IntegrityError:
            # 같은 계정의 첫 로그인이 동시에 두 번 들어왔다. 먼저 만든 회원으로 로그인한다.
            session.rollback()
            identity = _find_identity(session, profile)
            if identity is None:
                raise
            is_new = False
    elif profile.email:
        identity.email = profile.email

    user = session.get_one(User, identity.user_id)
    if user.status != "active":
        session.rollback()
        raise ApiError("unauthorized")
    tokens = _open_session(session, user)
    session.commit()
    return tokens, is_new


def _open_session(session: Session, user: User) -> IssuedTokens:
    now = datetime.now(UTC)
    refresh = secrets.token_urlsafe(48)
    login = AuthSession(
        user_id=user.id, refresh_token_hash=_hash(refresh), expires_at=now + SESSION_LIFETIME
    )
    session.add(login)
    user.last_seen_at = now
    session.flush()
    return IssuedTokens(_access_token(user.id, login.id), refresh)


def rotate(session: Session, refresh_token: str) -> IssuedTokens:
    """리프레시 토큰을 새것으로 바꾼다. 이미 바뀐 토큰이 다시 오면 탈취로 보고 세션을 끊는다."""
    token_hash, now = _hash(refresh_token), datetime.now(UTC)
    login = session.scalar(
        select(AuthSession)
        .where(
            or_(
                AuthSession.refresh_token_hash == token_hash,
                AuthSession.previous_token_hash == token_hash,
            )
        )
        .with_for_update()
    )
    if login is None or login.revoked_at is not None or login.expires_at <= now:
        raise ApiError("unauthorized")
    if login.refresh_token_hash != token_hash:
        login.revoked_at = now
        session.commit()
        raise ApiError("unauthorized")
    user = session.get_one(User, login.user_id)
    if user.status != "active":
        raise ApiError("unauthorized")

    refresh = secrets.token_urlsafe(48)
    login.previous_token_hash = login.refresh_token_hash
    login.refresh_token_hash = _hash(refresh)
    login.expires_at = now + SESSION_LIFETIME
    user.last_seen_at = now
    session.commit()
    return IssuedTokens(_access_token(user.id, login.id), refresh)


def revoke(session: Session, session_id: uuid.UUID) -> None:
    session.get_one(AuthSession, session_id).revoked_at = datetime.now(UTC)
    session.commit()


def owns_identity(session: Session, user_id: uuid.UUID, profile: SocialProfile) -> bool:
    identity = _find_identity(session, profile)
    return identity is not None and identity.user_id == user_id


def provider_of(session: Session, user_id: uuid.UUID) -> str | None:
    return session.scalar(select(AuthIdentity.provider).where(AuthIdentity.user_id == user_id))


def read_me(session: Session, user: User) -> Me:
    identity = session.scalars(select(AuthIdentity).where(AuthIdentity.user_id == user.id)).one()
    return Me(
        id=user.id,
        provider=identity.provider,
        provider_email=identity.email,
        pet_id=session.scalar(select(Pet.id).where(Pet.user_id == user.id)),
        created_at=user.created_at,
    )
