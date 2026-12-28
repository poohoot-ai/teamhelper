"""AI 입력·출력 형식. 프롬프트와 모델이 바뀌어도 이 형식은 그대로 둔다.

AI에는 처리에 필요한 값만 넘긴다. 회원 ID, 이메일, 파일 경로는 넣지 않는다.
"""

import uuid
from datetime import date, time
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

ActivityType = Literal["walk", "vet", "grooming", "other"]
TimeOfDay = Literal["morning", "afternoon", "evening"]
Species = Literal["dog", "cat"]
KnowledgeCategory = Literal["food", "disease"]


# --- 기록 추출 ---


class RecordContext(BaseModel):
    """추출에 필요한 배경. today는 '어제' 같은 말을 날짜로 바꿀 때 쓰는 한국 날짜이다."""

    today: date
    pet_name: str
    species: Species
    # 되묻는 중이거나 이어서 물은 질문이 있으면 그 질문. 답인지 새 이야기인지 구분할 때 쓴다.
    open_question: str | None = None


class ExtractedActivity(BaseModel):
    activity_type: ActivityType
    title: str = Field(max_length=60)
    description: str | None = None
    occurred_on: date | None = None  # 말하지 않았으면 None. 서버가 게시일로 채운다.
    time_of_day: TimeOfDay | None = None
    occurred_time: time | None = None


class ExtractedHealthNote(BaseModel):
    note_type: Literal["symptom", "medication", "other"]
    content: str
    noted_on: date | None = None


class ExtractedWeight(BaseModel):
    value: Decimal
    unit: Literal["kg", "g"] | None  # 단위를 말하지 않았으면 None. 추측하지 않고 되묻는다.
    measured_on: date | None = None


class KnowledgeQuestion(BaseModel):
    category: KnowledgeCategory
    subject: str
    ate: bool = False  # 실제로 먹었거나 먹은 것으로 의심되면 True


class RecordExtraction(BaseModel):
    activities: list[ExtractedActivity] = Field(default_factory=list)
    health_notes: list[ExtractedHealthNote] = Field(default_factory=list)
    weight: ExtractedWeight | None = None
    questions: list[KnowledgeQuestion] = Field(default_factory=list)
    answers_open_question: bool = False


# --- 사진 검수와 그룹 나누기 ---


class PhotoInput(BaseModel):
    """검수할 사진. 위치·기기 정보를 지운 이미지만 넣는다."""

    photo_id: uuid.UUID
    image: bytes = Field(repr=False)
    mime_type: str


class PhotoSummary(BaseModel):
    """사진 1장의 짧은 요약. 추정값이며 저장하면 지운다 (DB 설계서 6.2 photos.analysis)."""

    photo_id: uuid.UUID
    situation: str = Field(max_length=100)
    confidence: float = Field(ge=0, le=1)
    time_hint: str | None = None
    same_as_previous: bool | None = None


class ProposedGroup(BaseModel):
    photo_ids: list[uuid.UUID] = Field(min_length=1)
    label: str
    content: str | None = None
    activity_type: ActivityType | None = None
    activity_key: str | None = None
    uncertain: bool


class PhotoGrouping(BaseModel):
    """그룹이 1개이고 uncertain이 False일 때만 확인 없이 저장할 수 있다."""

    groups: list[ProposedGroup] = Field(min_length=1)


# --- 진료 문서 ---


class RawDocumentImage(BaseModel):
    """보호자가 올린 원본. 외부로 보내지 않는다."""

    image: bytes = Field(repr=False)
    mime_type: str


class MaskedDocumentImage(BaseModel):
    """개인정보를 가린 이미지. 외부 추출 AI에는 이 형식만 넘길 수 있다."""

    image: bytes = Field(repr=False)
    mime_type: str


class MaskingResult(BaseModel):
    masked: MaskedDocumentImage
    masked_count: int = Field(ge=0)


class PrivacyCheck(BaseModel):
    """가린 뒤에도 남은 위험. 하나라도 있으면 외부로 보내지 않는다."""

    unresolved_labels: list[str] = Field(default_factory=list)

    @property
    def is_safe(self) -> bool:
        return not self.unresolved_labels


class ExtractedMedicalItem(BaseModel):
    category: Literal["test", "prescription", "vaccination", "finding"]
    name: str
    value: str | None = None
    unit: str | None = None
    note: str | None = None


class MedicalExtraction(BaseModel):
    """읽지 못한 값은 추측하지 않고 None으로 두며 uncertain에 필드 이름을 적는다."""

    visited_on: date | None = None
    hospital_name: str | None = None
    visit_type: Literal["consultation", "test", "prescription", "vaccination"] | None = None
    summary: str | None = None
    items: list[ExtractedMedicalItem] = Field(default_factory=list)
    document_type: Literal["diagnosis", "test_result", "prescription", "other"] | None = None
    weight_kg: Decimal | None = None
    uncertain: list[str] = Field(default_factory=list)


# --- 지식 검색 (RAG) ---


class KnowledgeQuery(BaseModel):
    """종, 대상, 일반적인 상황만 담는다. 반려동물 이름이나 건강 기록은 넣지 않는다."""

    category: KnowledgeCategory
    species: Species
    subject: str
    context: str | None = None


class KnowledgeHit(BaseModel):
    document_id: uuid.UUID
    title: str
    content: str
    source_org: str
    source_url: str
    source_updated_on: date
    score: float
