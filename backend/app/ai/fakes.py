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

from app.ai.extraction import Analysis, local_answer, questions
from app.ai.extraction.facts import compact, fragments, ground
from app.ai.intent import Plan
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
    if ("몸무게" in text or "체중" in text or (pet_name and text.startswith(pet_name))) and (match := _BARE_NUMBER.search(text)):
        return ExtractedWeight(value=Decimal(match[1]), unit=None, measured_on=day)
    return None


_DIAGNOSIS = re.compile(r"(?:병|염|탈구|당뇨)(?:인걸까|인가요|일까|이야|야|맞아)")
_RESTRICTED = re.compile(
    r"확정진단|진단해|약추천|처방해|처방받아야|약처방|약용량|투약량|맛집|"
    r"날씨(?:를|가|는)?(?:알려|어때|어떻|예보|궁금|[?？])"
)


def _record_text(text: str) -> str:
    """진단·처방 요청 안의 증상이나 용량을 별도 기록으로 만들지 않는다."""
    return " ".join(
        part for part in fragments(text)
        if not (_RESTRICTED.search(compact(part)) or _DIAGNOSIS.search(compact(part)))
    )


class FakeIntentClassifier:
    """무키 개발용 결정적 분류 대역. 실제 분류와 같은 도구 계약을 지킨다."""

    def plan(self, text: str, context: RecordContext) -> Plan:
        value = compact(text)
        intents: list[str] = []
        topics = list(dict.fromkeys(q.category for q in questions(text, ["food", "disease"])))
        patient = r"우리(?:집)?(?:개|강아지|고양이|아이)|반려동물"
        # 제한된 요청과 별개의 기록은 남기되 원문 대조는 전체 글로 한다.
        diagnosis = re.search(patient, value) and _DIAGNOSIS.search(value)
        if diagnosis:
            topics = [topic for topic in topics if topic != "disease"]
        if diagnosis or _RESTRICTED.search(value):
            intents.append("out_of_scope")
            text = _record_text(text)
            value = compact(text)
        if re.search(r"사진.*(?:찾|검색|보여)", value):
            intents.append("photo_search")
        if "앨범" in value:
            intents.append("album")
        if re.search(r"진료서|진단서|영수증|의무기록", value):
            intents.append("medical_document")
        if re.search(r"예약|예정|일정|내일|모레|다음주", value):
            intents.append("schedule")
        intents.extend(topics)
        if _first_activity(text):
            intents.append("activity")
        if _weight(text, context.pet_name, None):
            intents.append("weight")
        if any(marker in text for marker in _NOTES):
            intents.append("health_note")
        if not intents:
            if re.search(r"안녕|반가워|고마워|심심해|농담|날씨", value):
                return Plan("route_request", ["out_of_scope"])
            return Plan("ask_clarification", ["unknown"])
        tool = "extract_record" if {"weight", "activity", "health_note"}.intersection(intents) else "route_request"
        return Plan(tool, intents)


class FakeRecordExtractor:
    def __init__(self) -> None:
        self.classifier = FakeIntentClassifier()

    def extract(self, text: str, context: RecordContext) -> RecordExtraction:
        return self.analyze(text, context).record

    def analyze(self, text: str, context: RecordContext) -> Analysis:
        if local := local_answer(text, context):
            return local
        safe = re.sub(re.escape(context.pet_name) + r"(?=이|가|은|는|랑|와)", "반려동물", text) if context.pet_name else text
        plan = self.classifier.plan(safe, context)
        plan.check(context)
        result = Analysis(list(plan.intents), engine="fake")
        record = result.record
        if {"food", "disease"}.intersection(plan.intents):
            record.questions = questions(safe, plan.intents)
        if plan.tool == "extract_record":
            candidate = _record_text(text) if "out_of_scope" in plan.intents else text
            day = context.today - timedelta(days=1) if "어제" in candidate else None
            period = next((time for word, time in _TIMES.items() if word in candidate), None)
            record.activities = [
                ExtractedActivity(activity_type=kind, title=title, occurred_on=day, time_of_day=period)
                for word, (kind, title) in _ACTIVITIES.items() if word in candidate
            ]
            kinds = dict.fromkeys(kind for word, kind in _NOTES.items() if word in candidate)
            record.health_notes = [
                ExtractedHealthNote(note_type=kind, content=text, noted_on=day) for kind in kinds
            ]
            record.weight = _weight(candidate, context.pet_name, day)
            ground(record, text, context.pet_name, context.today, actual_foods=set())
        # 이관할 요청에 실제로 수행하지 않은 기록 동작을 표시하지 않는다.
        if not record.activities and "schedule" in result.intents:
            result.intents = [kind for kind in result.intents if kind != "activity"]
        if not record.model_dump(exclude_defaults=True) and not set(plan.intents) & {
            "out_of_scope", "unknown", "schedule", "photo_search", "album", "medical_document"
        }:
            result.intents = ["no_record"]
        result.collect()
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
