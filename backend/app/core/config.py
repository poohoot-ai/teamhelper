"""환경변수 설정. 비밀값은 코드에 두지 않고 환경변수로만 받는다."""

import secrets
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Literal, Self

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """환경변수 이름은 필드 이름의 대문자와 같다(DATABASE_URL, AUTH_SECRET 등)."""

    # hide_input_in_errors: 설정 오류 문구에 비밀값이 찍히지 않게 한다.
    model_config = SettingsConfigDict(
        env_ignore_empty=True, extra="ignore", hide_input_in_errors=True
    )

    app_env: Literal["local", "production"] = "local"
    log_level: str = "INFO"
    # 예: postgresql+psycopg://사용자:비밀번호@localhost:5432/crumbie
    database_url: SecretStr | None = None
    storage_dir: Path = Field(
        default_factory=lambda: Path(tempfile.gettempdir()) / "crumbie-storage"
    )

    # 백그라운드 작업을 동시에 몇 개 처리할지. 0이면 이 서버에서는 처리하지 않는다.
    job_workers: int = Field(default=3, ge=0, le=20)
    # 사진 검수 신뢰도가 이보다 낮으면 바로 저장하지 않고 보호자에게 확인한다(잠정값).
    photo_confidence_threshold: float = Field(default=0.7, ge=0, le=1)

    # 사용자가 접속하는 주소. 카카오·구글에 등록하는 redirect URI의 앞부분이다.
    app_base_url: str = "http://localhost:3000"
    # 로그인 토큰 서명 키. 없으면 서버를 켤 때마다 새로 만들어 기존 로그인이 풀린다.
    auth_secret: SecretStr = Field(default_factory=lambda: SecretStr(secrets.token_urlsafe(48)))
    kakao_client_id: str | None = None
    kakao_client_secret: SecretStr | None = None
    google_client_id: str | None = None
    google_client_secret: SecretStr | None = None
    # RAG 임베딩. 키가 없으면 가짜 임베딩을 쓴다(시험·개발용).
    openai_api_key: SecretStr | None = None
    # 기존 OPENAI_API_KEY 하나로만 호출한다. 역할별 허용 모델만 선택할 수 있다.
    intent_model: Literal["gpt-6-luna", "gpt-5.4-mini"] = "gpt-6-luna"
    record_model: Literal["gpt-6-luna", "gpt-5.4-mini"] = "gpt-5.4-mini"
    embedding_model: str = "text-embedding-3-small"
    # 질문과 자료 조각의 거리(코사인)가 이보다 멀면 근거로 쓰지 않는다(잠정값).
    knowledge_max_distance: float = Field(default=0.6, gt=0, le=2)

    # 카카오·구글 없이 로그인하는 개발용 API. 운영 환경에서는 켤 수 없다.
    dev_login_enabled: bool = False

    @model_validator(mode="after")
    def _check_production(self) -> Self:
        if self.app_env != "production":
            return self
        if self.dev_login_enabled:
            raise ValueError("DEV_LOGIN_ENABLED must be off in production")
        if "auth_secret" not in self.model_fields_set:
            raise ValueError("AUTH_SECRET is required in production")
        if len(self.auth_secret.get_secret_value()) < 32:
            raise ValueError("AUTH_SECRET must be at least 32 characters")
        if not self.app_base_url.startswith("https://"):
            raise ValueError("APP_BASE_URL must start with https:// in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
