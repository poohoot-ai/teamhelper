"""가짜 AI. 네트워크와 키 없이 항상 같은 결과를 준다. 정확도를 보여주는 코드가 아니다."""

import re
import uuid
from collections.abc import Mapping, Sequence
from datetime import date, timedelta
from decimal import Decimal

from app.ai.interfaces import PHOTOS_PER_REVIEW, AiServices
from app.ai.schemas import (
    ActivityType,
    ExtractedActivity,
    ExtractedHealthNote,
    ExtractedMedicalItem,
    ExtractedWeight,
    KnowledgeHit,
    KnowledgeQuery,
    KnowledgeQuestion,
    MaskedDocumentImage,
    MaskingResult,
    MedicalExtraction,
    PhotoGrouping,
    PhotoInput,
    PhotoSummary,
    PrivacyCheck,
    ProposedGroup,
    RawDocumentImage,
    RecordContext,
    RecordExtraction,
)

_ACTIVITIES: dict[str, tuple[ActivityType, str]] = {
    "산책": ("walk", "산책"),
    "병원": ("vet", "병원 방문"),
    "미용": ("grooming", "미용"),
}
_SYMPTOMS = ("기침", "구토", "설사")
_FOODS = ("포도", "초콜릿", "양파")
_WEIGHT = re.compile(r"(\d+(?:\.\d+)?)\s*(kg|킬로|g|그램)", re.IGNORECASE)


def _first_activity(text: str) -> tuple[ActivityType, str] | None:
    return next((found for word, found in _ACTIVITIES.items() if word in text), None)


class FakeRecordExtractor:
    def extract(self, text: str, context: RecordContext) -> RecordExtraction:
        food = next((word for word in _FOODS if word in text), None)
        if food and "?" in text:
            return RecordExtraction(question=KnowledgeQuestion(category="food", subject=food))

        day = context.today - timedelta(days=1) if "어제" in text else None
        weight = _WEIGHT.search(text)
        return RecordExtraction(
            activities=[
                ExtractedActivity(
                    activity_type=kind, title=title, description=text, occurred_on=day
                )
                for word, (kind, title) in _ACTIVITIES.items()
                if word in text
            ],
            health_notes=[
                ExtractedHealthNote(note_type="symptom", content=text, noted_on=day)
                for word in _SYMPTOMS
                if word in text
            ][:1],
            weight=ExtractedWeight(
                value=Decimal(weight[1]),
                unit="kg" if weight[2].lower() in {"kg", "킬로"} else "g",
                measured_on=day,
            )
            if weight
            else None,
        )


class FakePhotoReviewer:
    """situations에 사진별 상황을 넣으면 상황이 섞인 업로드를 흉내 낼 수 있다."""

    def __init__(self, situations: Mapping[uuid.UUID, str] | None = None) -> None:
        self._situations = dict(situations or {})

    def review(self, photos: Sequence[PhotoInput]) -> list[PhotoSummary]:
        if not 1 <= len(photos) <= PHOTOS_PER_REVIEW:
            raise ValueError("review takes 1 or 2 photos")
        names = [self._situations.get(photo.photo_id, "야외 산책") for photo in photos]
        return [
            PhotoSummary(
                photo_id=photo.photo_id,
                situation=name,
                confidence=0.9,
                same_as_previous=names[index - 1] == name if index else None,
            )
            for index, (photo, name) in enumerate(zip(photos, names, strict=True))
        ]


class FakePhotoGrouper:
    def group(self, summaries: Sequence[PhotoSummary], text: str | None) -> PhotoGrouping:
        by_situation: dict[str, list[uuid.UUID]] = {}
        for summary in summaries:
            by_situation.setdefault(summary.situation, []).append(summary.photo_id)
        activity = _first_activity(text or "")
        return PhotoGrouping(
            groups=[
                ProposedGroup(
                    photo_ids=photo_ids,
                    label=situation,
                    content=text if index == 0 else None,
                    activity_type=activity[0] if activity and index == 0 else None,
                    activity_key="a1" if activity and index == 0 else None,
                    uncertain=len(by_situation) > 1,
                )
                for index, (situation, photo_ids) in enumerate(by_situation.items())
            ]
        )


class FakeDocumentMasker:
    def mask(self, document: RawDocumentImage, labels: Sequence[str] = ()) -> MaskingResult:
        masked = MaskedDocumentImage(image=document.image, mime_type=document.mime_type)
        return MaskingResult(masked=masked, masked_count=2 + len(labels))


class FakePrivacyChecker:
    """unresolved_labels를 넣으면 개인정보가 남은 문서를 흉내 낼 수 있다."""

    def __init__(self, unresolved_labels: Sequence[str] = ()) -> None:
        self._unresolved_labels = list(unresolved_labels)

    def check(self, masked: MaskedDocumentImage) -> PrivacyCheck:
        return PrivacyCheck(unresolved_labels=self._unresolved_labels)


class FakeMedicalDocumentExtractor:
    def extract(self, masked: MaskedDocumentImage) -> MedicalExtraction:
        return MedicalExtraction(
            visited_on=date(2026, 11, 15),
            visit_type="vaccination",
            summary="종합백신 2차 접종",
            items=[ExtractedMedicalItem(category="vaccination", name="DHPPL 2차")],
            document_type="diagnosis",
            weight_kg=Decimal("4.1"),
            uncertain=["hospital_name"],
        )


class FakeKnowledgeSearcher:
    """실제 의학 정보로 보이지 않도록 시험용 문구만 준다."""

    def search(self, query: KnowledgeQuery, limit: int = 3) -> list[KnowledgeHit]:
        if query.category != "food" or query.subject not in _FOODS:
            return []
        return [
            KnowledgeHit(
                document_id=uuid.UUID("0193a1b2-0900-7000-8000-000000000900"),
                title=f"[시험용 자료] {query.subject}",
                content="시험용 문구입니다. 실제 안내에 쓰지 않습니다.",
                source_org="시험용 출처",
                source_url="https://example.com/test-source",
                source_updated_on=date(2026, 1, 1),
                score=1.0,
            )
        ][:limit]


def fake_ai_services() -> AiServices:
    return AiServices(
        record_extractor=FakeRecordExtractor(),
        photo_reviewer=FakePhotoReviewer(),
        photo_grouper=FakePhotoGrouper(),
        document_masker=FakeDocumentMasker(),
        privacy_checker=FakePrivacyChecker(),
        medical_extractor=FakeMedicalDocumentExtractor(),
        knowledge_searcher=FakeKnowledgeSearcher(),
    )
