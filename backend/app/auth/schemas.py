"""계정·인증 응답 모델 (API 설계서 6.2)."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Provider = Literal["kakao", "google"]
OAuthMode = Literal["login", "reauth"]


class Me(BaseModel):
    """내 계정 (6.2)"""

    id: uuid.UUID
    provider: Provider
    provider_email: str | None
    pet_id: uuid.UUID | None
    created_at: datetime


class DevLogin(BaseModel):
    """개발용 로그인 요청. 이름이 같으면 같은 시험 회원으로 로그인한다."""

    provider: Provider = "kakao"
    name: str = Field(default="tester", pattern=r"^[a-z0-9-]{1,30}$")
