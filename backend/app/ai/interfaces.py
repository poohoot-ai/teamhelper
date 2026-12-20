"""AI 기능의 인터페이스. 실제 구현과 가짜 구현이 같은 모양을 지킨다.

실패하면 AiUnavailableError 또는 AiTimeoutError를 낸다. 그러면 API는 503, 504로 응답한다.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from app.ai.schemas import (
    KnowledgeHit,
    KnowledgeQuery,
    MaskedDocumentImage,
    MaskingResult,
    MedicalExtraction,
    PhotoGrouping,
    PhotoInput,
    PhotoSummary,
    PrivacyCheck,
    RawDocumentImage,
    RecordContext,
    RecordExtraction,
)

PHOTOS_PER_REVIEW = 2


class RecordExtractor(Protocol):
    def extract(self, text: str, context: RecordContext) -> RecordExtraction:
        """글에서 활동, 건강 메모, 몸무게, 질문을 나눠 뽑는다."""
        ...


class PhotoReviewer(Protocol):
    def review(self, photos: Sequence[PhotoInput]) -> list[PhotoSummary]:
        """사진 1~2장을 받아 같은 순서로 사진마다 요약 1개를 준다."""
        ...


class PhotoGrouper(Protocol):
    def group(self, summaries: Sequence[PhotoSummary], text: str | None) -> PhotoGrouping:
        """요약과 글만 비교해 그룹을 제안한다. 원본 사진은 받지 않는다."""
        ...


class DocumentMasker(Protocol):
    def mask(self, document: RawDocumentImage, labels: Sequence[str] = ()) -> MaskingResult:
        """서버 안에서 개인정보를 찾아 가린다. labels가 있으면 그 부분을 더 가린다."""
        ...


class PrivacyChecker(Protocol):
    def check(self, masked: MaskedDocumentImage) -> PrivacyCheck:
        """가린 이미지에 개인정보가 남았는지 서버 안에서 검사한다."""
        ...


class MedicalDocumentExtractor(Protocol):
    def extract(self, masked: MaskedDocumentImage) -> MedicalExtraction:
        """가린 이미지만 외부 AI로 보내 항목을 읽는다. 동의와 PrivacyCheck.is_safe가 먼저이다."""
        ...


class KnowledgeSearcher(Protocol):
    def search(self, query: KnowledgeQuery, limit: int = 3) -> list[KnowledgeHit]:
        """검수된 자료만 찾는다. 근거가 없으면 빈 목록을 준다."""
        ...


@dataclass(frozen=True)
class AiServices:
    record_extractor: RecordExtractor
    photo_reviewer: PhotoReviewer
    photo_grouper: PhotoGrouper
    document_masker: DocumentMasker
    privacy_checker: PrivacyChecker
    medical_extractor: MedicalDocumentExtractor
    knowledge_searcher: KnowledgeSearcher
