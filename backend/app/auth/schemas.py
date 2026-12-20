"""계정·인증 응답 모델 (API 설계서 6.2)."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

Provider = Literal["kakao", "google"]
OAuthMode = Literal["login", "reauth"]


class Me(BaseModel):
    """내 계정 (6.2)"""

    id: uuid.UUID
    provider: Provider
    provider_email: str | None
    pet_id: uuid.UUID | None
    created_at: datetime
