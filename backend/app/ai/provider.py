"""API가 쓸 AI를 고르는 곳. 실제 AI가 준비되면 여기만 하나씩 바꾼다."""

from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from app.ai.fakes import fake_ai_services
from app.ai.interfaces import AiServices


@lru_cache
def get_ai_services() -> AiServices:
    return fake_ai_services()


AiDep = Annotated[AiServices, Depends(get_ai_services)]
