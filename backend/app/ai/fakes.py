"""가짜 AI. 네트워크와 키 없이 항상 같은 결과를 준다. 정확도를 보여주는 코드가 아니다."""

import io
import re
import uuid
from collections.abc import Mapping, Sequence
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from PIL import Image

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
    TimeOfDay,
)

_ACTIVITIES: dict[str, tuple[ActivityType, str]] = {
    "산책": ("walk", "산책"),
    "병원": ("vet", "병원 방문"),
    "미용": ("grooming", "미용"),
}
_NOTES: dict[str, Literal["symptom", "medication"]] = {
    "기침": "symptom",
    "구토": "symptom",
    "설사": "symptom",
    "약 먹": "medication",
    "투약": "medication",
}
_TIMES: dict[str, TimeOfDay] = {"아침": "morning", "오후": "afternoon", "저녁": "evening"}
_FOODS = ("포도", "초콜릿", "양파")
_NUMBER = r"(\d+(?:\.\d+)?)"
_WEIGHT = re.compile(_NUMBER + r"\s*(kg|킬로|키로|그램|g)", re.IGNORECASE)
_BARE_NUMBER = re.compile(_NUMBER + r"(?![\d.]*\s*(?:분|시간|시|번|마리|살|개월|일|월|년|장))")


def _first_activity(text: str) -> tuple[ActivityType, str] | None:
    return next((found for word, found in _ACTIVITIES.items() if word in text), None)


def _weight(text: str, pet_name: str, day: date | None) -> ExtractedWeight | None:
    if match := _WEIGHT.search(text):
        unit = "g" if match[2].lower() in {"g", "그램"} else "kg"
        return ExtractedWeight(value=Decimal(match[1]), unit=unit, measured_on=day)
    # "초코 4.5", "몸무게 4.5"처럼 단위가 없으면 추측하지 않고 비워 둔다.
    if ("몸무게" in text or text.startswith(pet_name)) and (match := _BARE_NUMBER.search(text)):
        return ExtractedWeight(value=Decimal(match[1]), unit=None, measured_on=day)
    return None


class FakeRecordExtractor:
    def extract(self, text: str, context: RecordContext) -> RecordExtraction:
        day = None
        if "어제" in text:
            day = context.today - timedelta(days=1)
        elif "내일" in text:
            day = context.today + timedelta(days=1)

        food = next((word for word in _FOODS if word in text), None)
        ate = food is not None and "먹었" in text
        question = None
        if food and (ate or "?" in text):
            question = KnowledgeQuestion(category="food", subject=food, ate=ate)
        if question and not ate:
            return RecordExtraction(question=question)

        time_of_day = next((value for word, value in _TIMES.items() if word in text), None)
        note_type = next((kind for word, kind in _NOTES.items() if word in text), None)
        result = RecordExtraction(
            activities=[
                ExtractedActivity(
                    activity_type=kind, title=title, occurred_on=day, time_of_day=time_of_day
                )
                for word, (kind, title) in _ACTIVITIES.items()
                if word in text
            ],
            health_notes=[ExtractedHealthNote(note_type=note_type, content=text, noted_on=day)]
            if note_type
            else [],
            weight=_weight(text, context.pet_name, day),
            question=question,
        )
        if ate:
            result.health_notes.append(
                ExtractedHealthNote(note_type="other", content=text, noted_on=day)
            )
        has_record = bool(result.activities or result.health_notes or result.weight)
        says_how_long = re.search(r"\d+\s*(분|시간)", text) is not None
        result.answers_open_question = context.open_question is not None and (
            says_how_long or not (has_record or "?" in text)
        )
        return result


def _situation(photo: PhotoInput) -> str:
    """가로 사진은 산책, 세로 사진은 집으로 본다. 섞어 올리면 그룹 확인 화면을 시험할 수 있다."""
    try:
        with Image.open(io.BytesIO(photo.image)) as image:
            return "집에서 휴식" if image.height > image.width else "야외 산책"
    except OSError:
        return "야외 산책"


class FakePhotoReviewer:
    """situations에 사진별 상황을 넣으면 상황이 섞인 업로드를 흉내 낼 수 있다."""

    def __init__(self, situations: Mapping[uuid.UUID, str] | None = None) -> None:
        self._situations = dict(situations or {})

    def review(self, photos: Sequence[PhotoInput]) -> list[PhotoSummary]:
        if not 1 <= len(photos) <= PHOTOS_PER_REVIEW:
            raise ValueError("review takes 1 or 2 photos")
        names = [self._situations.get(photo.photo_id) or _situation(photo) for photo in photos]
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
