"""환경변수 설정. 비밀값은 코드에 두지 않고 환경변수로만 받는다."""

import tempfile
from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """환경변수 이름은 필드 이름의 대문자와 같다(DATABASE_URL, STORAGE_DIR, LOG_LEVEL)."""

    model_config = SettingsConfigDict(env_ignore_empty=True, extra="ignore")

    # 예: postgresql+psycopg://사용자:비밀번호@localhost:5432/crumbie
    database_url: SecretStr | None = None
    storage_dir: Path = Field(
        default_factory=lambda: Path(tempfile.gettempdir()) / "crumbie-storage"
    )
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()
