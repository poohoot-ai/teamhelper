"""건강관리 요청·응답 모델 (API 설계서 5.6, 6.22~6.27)."""

import uuid
from datetime import date, datetime
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.core.errors import field_error
from app.core.schemas import PastDate, Ref, WeightKg
from app.health.examples import (
    HEALTH_NOTE_UPDATE,
    HEALTH_PROFILE,
    MEDICAL_APPROVAL,
    MEDICAL_VISIT_CREATE,
    MEDICAL_VISIT_UPDATE,
    WEIGHT_UPDATE,
)

VisitType = Literal["consultation", "test", "prescription", "vaccination"]
DocumentType = Literal["diagnosis", "test_result", "prescription", "other"]
RecordStatus = Literal["none", "exists"]
ProfileNote = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


def _reject_nulls(model: BaseModel, *fields: str) -> None:
    """수정 요청에서 비울 수 없는 필드에 null을 보내면 거절한다."""
    for field in fields:
        if field in model.model_fields_set and getattr(model, field) is None:
            raise field_error(field, "비울 수 없는 항목이에요.")


class HealthProfile(BaseModel):
    """건강 프로필 (6.21). 요청(API-042)에도 같이 쓴다. null은 미기록, none은 확인 후 없음이다."""

    model_config = ConfigDict(json_schema_extra={"example": HEALTH_PROFILE})

    is_neutered: bool | None = None
    allergy_status: RecordStatus | None = None
    allergy_note: ProfileNote | None = None
    condition_status: RecordStatus | None = None
    condition_note: ProfileNote | None = None

    @model_validator(mode="after")
    def _note_only_when_exists(self) -> Self:
        for name in ("allergy", "condition"):
            exists = getattr(self, f"{name}_status") == "exists"
            if exists and getattr(self, f"{name}_note") is None:
                raise field_error(f"{name}_note", "내용을 입력해 주세요.")
            if not exists and getattr(self, f"{name}_note") is not None:
                raise field_error(f"{name}_note", "있음을 골랐을 때만 입력할 수 있어요.")
        return self


class Weight(BaseModel):
    """몸무게 (6.22)"""

    id: uuid.UUID
    measured_on: date
    weight_kg: WeightKg
    source: Literal["chat", "document"]
    medical_visit_id: uuid.UUID | None


class HealthNote(BaseModel):
    """건강 메모 (6.23)"""

    id: uuid.UUID
    noted_on: date
    note_type: Literal["symptom", "medication", "other"]
    content: str
    medical_visit_id: uuid.UUID | None


class MedicalItem(BaseModel):
    """진료 세부 항목 (6.24). 요청에도 같이 쓴다."""

    category: Literal["test", "prescription", "vaccination", "finding"]
    name: str
    value: str | None = None
    unit: str | None = None
    note: str | None = None


class MedicalVisit(BaseModel):
    """진료 기록 (6.25)"""

    id: uuid.UUID
    activity: Ref | None
    visited_on: date
    hospital_name: str | None
    visit_type: VisitType
    summary: str
    items: list[MedicalItem]
    document_type: DocumentType
    entry_method: Literal["extracted", "manual"]
    approved_at: datetime


class MedicalDraft(BaseModel):
    """진료 문서 초안 (6.26). 읽지 못한 값은 null이고 uncertain에 필드 이름을 적는다."""

    visited_on: date | None
    hospital_name: str | None
    visit_type: VisitType | None
    summary: str | None
    items: list[MedicalItem]
    document_type: DocumentType | None
    weight_kg: WeightKg | None
    uncertain: list[str]


class MedicalDocument(BaseModel):
    """진료 문서 처리 (6.27)"""

    id: uuid.UUID
    status: Literal[
        "uploaded",
        "processing",
        "needs_confirmation",
        "review",
        "completed",
        "cancelled",
        "failed",
        "expired",
    ]
    masked_count: int
    unresolved_labels: list[str]
    draft: MedicalDraft | None
    duplicate_visits: list[Ref]
    same_visit_activities: list[Ref]
    medical_visit_id: uuid.UUID | None
    error_code: str | None
    expires_at: datetime


class MedicalApproval(BaseModel):
    """진료 문서 승인 요청 (API-055)"""

    model_config = ConfigDict(json_schema_extra={"example": MEDICAL_APPROVAL})

    visited_on: PastDate
    hospital_name: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
        | None
    ) = None
    visit_type: VisitType
    summary: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    items: list[MedicalItem] = Field(default_factory=list, max_length=50)
    document_type: DocumentType
    weight_kg: WeightKg | None = None
    acknowledge_duplicate: bool = False
    visit_choice: Literal["same_visit", "new_visit"] | None = None
    activity_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def _same_visit_needs_activity(self) -> Self:
        if self.visit_choice == "same_visit" and self.activity_id is None:
            raise field_error("activity_id", "같은 방문인 활동을 골라 주세요.")
        return self


class MedicalVisitCreate(MedicalApproval):
    """진료 기록 직접 입력 요청 (API-095)"""

    model_config = ConfigDict(json_schema_extra={"example": MEDICAL_VISIT_CREATE})

    document_id: uuid.UUID | None = None


class WeightUpdate(BaseModel):
    """몸무게 수정 요청 (API-044). 보낸 필드만 바꾼다."""

    model_config = ConfigDict(json_schema_extra={"example": WEIGHT_UPDATE})

    measured_on: PastDate | None = None
    weight_kg: WeightKg | None = None

    @model_validator(mode="after")
    def _required_values(self) -> Self:
        _reject_nulls(self, "measured_on", "weight_kg")
        return self


class HealthNoteUpdate(BaseModel):
    """건강 메모 수정 요청 (API-047). medical_visit_id에 null을 보내면 연결을 푼다."""

    model_config = ConfigDict(json_schema_extra={"example": HEALTH_NOTE_UPDATE})

    noted_on: PastDate | None = None
    note_type: Literal["symptom", "medication", "other"] | None = None
    content: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
        | None
    ) = None
    medical_visit_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def _required_values(self) -> Self:
        _reject_nulls(self, "noted_on", "note_type", "content")
        return self


class MedicalVisitUpdate(BaseModel):
    """진료 기록 수정 요청 (API-050). items는 보낸 목록으로 통째로 바꾼다."""

    model_config = ConfigDict(json_schema_extra={"example": MEDICAL_VISIT_UPDATE})

    visited_on: PastDate | None = None
    hospital_name: (
        Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None
    ) = None
    visit_type: VisitType | None = None
    summary: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
        | None
    ) = None
    items: Annotated[list[MedicalItem], Field(max_length=50)] | None = None

    @model_validator(mode="after")
    def _required_values(self) -> Self:
        _reject_nulls(self, "visited_on", "visit_type", "summary", "items")
        return self
