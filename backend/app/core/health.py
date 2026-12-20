"""서비스 상태 확인 (API-081, API-082). 배포 환경의 자동 복구가 쓴다."""

import logging
import tempfile
from collections.abc import Callable
from typing import Literal

from fastapi import APIRouter, Response
from pydantic import BaseModel
from sqlalchemy import text

from app.core.config import get_settings
from app.core.db import get_engine

logger = logging.getLogger("crumbie.health")
router = APIRouter(tags=["health"])

State = Literal["ok", "unavailable"]


class HealthStatus(BaseModel):
    """서비스 상태 (6.42)"""

    status: State
    checks: dict[str, State]


def check_database() -> None:
    with get_engine().connect() as connection:
        connection.execute(text("SELECT 1"))


def check_storage() -> None:
    """폴더를 만들고 실제로 써 볼 수 있는지 확인한다."""
    folder = get_settings().storage_dir
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryFile(dir=folder) as file:
        file.write(b"ok")


def _run(name: str, check: Callable[[], None]) -> State:
    try:
        check()
    except Exception as exc:
        # 오류 문구에는 접속 주소가 들어갈 수 있어 종류만 남긴다.
        logger.error("readiness check failed: %s (%s)", name, type(exc).__name__)
        return "unavailable"
    return "ok"


@router.get("/health", response_model=HealthStatus, summary="서비스 상태 확인 (API-081)")
def health() -> HealthStatus:
    return HealthStatus(status="ok", checks={})


@router.get(
    "/health/ready",
    response_model=HealthStatus,
    summary="서비스 준비 상태 확인 (API-082)",
    responses={503: {"model": HealthStatus, "description": "DB나 파일 저장소에 이상이 있음"}},
)
def ready(response: Response) -> HealthStatus:
    checks = {
        "database": _run("database", check_database),
        "storage": _run("storage", check_storage),
    }
    status: State = "ok" if all(state == "ok" for state in checks.values()) else "unavailable"
    if status == "unavailable":
        response.status_code = 503
    return HealthStatus(status=status, checks=checks)
