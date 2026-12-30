"""가짜 AI. 네트워크와 키 없이 항상 같은 결과를 준다. 정확도를 보여주는 코드가 아니다."""

import io
import math
import re
import uuid
import zlib
from collections.abc import Mapping, Sequence
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from PIL import Image

from app.ai.extraction import emergency, questions
from app.ai.extraction.safety import examine
from app.ai.interfaces import EMBEDDING_DIMENSIONS, PHOTOS_PER_REVIEW, AiServices
from app.ai.schemas import (
    ActivityType,
    ExtractedActivity,
    ExtractedHealthNote,
    ExtractedMedicalItem,
    ExtractedWeight,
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


_DURATION = re.compile(r"[1-9]\d?\s*시간(?:\s*[1-5]?\d\s*분)?|[1-9]\d{0,2}\s*분")


def _walk_duration(text: str) -> str | None:
    """명시된 산책 소요 시간만 남긴다. 6시 40분과 40분 전은 소요 시간이 아니다."""
    found = []
    for match in _DURATION.finditer(text):
        before, after = text[:match.start()], text[match.end():]
        if re.search(r"(?:\d\s*시|[:\d.])\s*$", before):
            continue
        if re.match(r"\s*(?:전|뒤|후|에|쯤에|마다)", after):
            continue
        if re.match(r"\s*(?:동안|가량|정도|간|쯤)?\s*산책", after) or re.search(
            r"산책(?:을|은|도|만)?\s*$", before
        ):
            found.append(match[0])
    return found[0] if len(found) == 1 else None


class FakeRecordExtractor:
    def extract(self, text: str, context: RecordContext) -> RecordExtraction:
        day = None
        if "어제" in text:
            day = context.today - timedelta(days=1)
        elif "내일" in text:
            day = context.today + timedelta(days=1)

        # 가짜 공급자를 직접 주입한 시험도 동일한 섭취·의심·부정 판정기를 사용한다.
        exam = examine(text, context.pet_name)
        if exam.findings:
            return emergency(exam, text, context).record
        without_name = re.sub(re.escape(context.pet_name) + r"(?=이|가|은|는|랑|와)", "", text)
        topics = questions(without_name, ["food", "disease"])

        time_of_day = next((value for word, value in _TIMES.items() if word in text), None)
        note_type = next((kind for word, kind in _NOTES.items() if word in text), None)
        result = RecordExtraction(
            activities=[
                ExtractedActivity(
                    activity_type=kind, title=title, occurred_on=day, time_of_day=time_of_day,
                    description=_walk_duration(text) if kind == "walk" else None,
                )
                for word, (kind, title) in _ACTIVITIES.items()
                if word in text
            ],
            health_notes=[ExtractedHealthNote(note_type=note_type, content=text, noted_on=day)]
            if note_type
            else [],
            weight=_weight(text, context.pet_name, day),
            questions=topics,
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


class FakeEmbedder:
    """글자 두 개씩 묶어 벡터를 만든다. 같은 낱말이 많을수록 가깝다. 뜻은 이해하지 못한다."""

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        return [_bigram_vector(text) for text in texts]


def _bigram_vector(text: str) -> list[float]:
    vector = [0.0] * EMBEDDING_DIMENSIONS
    compact = "".join(text.split())
    for index in range(max(len(compact) - 1, 1)):
        vector[zlib.crc32(compact[index : index + 2].encode()) % EMBEDDING_DIMENSIONS] += 1.0
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


def fake_ai_services() -> AiServices:
    return AiServices(
        record_extractor=FakeRecordExtractor(),
        photo_reviewer=FakePhotoReviewer(),
        photo_grouper=FakePhotoGrouper(),
        document_masker=FakeDocumentMasker(),
        privacy_checker=FakePrivacyChecker(),
        medical_extractor=FakeMedicalDocumentExtractor(),
        embedder=FakeEmbedder(),
    )
