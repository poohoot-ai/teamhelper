"""실제 모델 선택과 개발용 추출기의 저장 전 검증."""

from dataclasses import replace
from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from app.ai.extraction import GPTRecordExtractor, local_answer
from app.ai.extraction.facts import ground
from app.ai.fakes import fake_ai_services
from app.ai.interfaces import AiServices, RecordExtractor
from app.ai.openai_embedder import OpenAiEmbedder
from app.ai.schemas import RecordContext, RecordExtraction
from app.core.config import get_settings


class _VerifiedRecords:
    """추출 기능만 있는 팀 개발용 구현에도 사실을 만들어 내지 않는 필터를 적용한다."""

    def __init__(self, delegate: RecordExtractor) -> None:
        self._delegate = delegate

    def extract(self, text: str, context: RecordContext) -> RecordExtraction:
        if local := local_answer(text, context):
            return local.record
        result = self._delegate.extract(text, context)
        ground(result, text, context.pet_name, context.today, actual_foods=set())
        return result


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
    elif not callable(getattr(services.record_extractor, "analyze", None)):
        # 분류와 원문 검증을 함께 제공하는 구현은 자체 검증을 한 번만 거친다.
        services = replace(services, record_extractor=_VerifiedRecords(services.record_extractor))
    return services


AiDep = Annotated[AiServices, Depends(get_ai_services)]
