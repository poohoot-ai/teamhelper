"""API가 쓸 AI를 고르는 곳. 실제 AI가 준비되면 여기만 하나씩 바꾼다."""

from dataclasses import replace
from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from app.ai.extraction import GPTRecordExtractor
from app.ai.fakes import fake_ai_services
from app.ai.interfaces import AiServices
from app.ai.openai_embedder import OpenAiEmbedder
from app.core.config import get_settings


@lru_cache
def get_ai_services() -> AiServices:
    services = fake_ai_services()
    settings = get_settings()
    if settings.openai_api_key:
        key = settings.openai_api_key.get_secret_value()
        services = replace(
            services,
            record_extractor=GPTRecordExtractor(
                key, intent_model=settings.intent_model, record_model=settings.record_model
            ),
            embedder=OpenAiEmbedder(
                key, settings.embedding_model
            ),
        )
    return services


AiDep = Annotated[AiServices, Depends(get_ai_services)]
