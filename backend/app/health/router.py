"""건강관리 API (API-043, 046, 049, 052~056, 095)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, File, Form, UploadFile

from app.core.db import SessionDep
from app.core.errors import ApiError, error_responses
from app.core.idempotency import IdempotencyKeyHeader
from app.core.schemas import CursorDep, DateRangeDep, Page
from app.core.security import OwnedPet
from app.core.stub import example, stub_summary
from app.health import service
from app.health.examples import (
    HEALTH_NOTES,
    MEDICAL_DOCUMENT,
    MEDICAL_VISIT,
    MEDICAL_VISITS,
    WEIGHTS,
)
from app.health.schemas import (
    HealthNote,
    MedicalApproval,
    MedicalDocument,
    MedicalVisit,
    MedicalVisitCreate,
    Weight,
)

router = APIRouter(prefix="/api/v1/pets/{pet_id}", tags=["health-records"])


@router.get(
    "/weights",
    response_model=Page[Weight],
    summary="몸무게 조회 (API-043)",
    responses={200: example(WEIGHTS), **error_responses(access="OWNER")},
)
def list_weights(pet: OwnedPet, period: DateRangeDep, session: SessionDep) -> Page[Weight]:
    return service.list_weights(session, pet, period)


@router.get(
    "/health-notes",
    response_model=Page[HealthNote],
    summary="건강 메모 조회 (API-046)",
    responses={200: example(HEALTH_NOTES), **error_responses(access="OWNER")},
)
def list_health_notes(pet: OwnedPet, page: CursorDep, session: SessionDep) -> Page[HealthNote]:
    return service.list_notes(session, pet, page)


@router.get(
    "/medical-visits",
    response_model=Page[MedicalVisit],
    summary=stub_summary("API-049", "진료 기록 조회"),
    responses={200: example(MEDICAL_VISITS), **error_responses(access="OWNER")},
)
def list_medical_visits(pet_id: uuid.UUID, page: CursorDep) -> Page[MedicalVisit]:
    return Page[MedicalVisit].model_validate(MEDICAL_VISITS)


@router.post(
    "/medical-visits",
    status_code=201,
    response_model=MedicalVisit,
    summary=stub_summary("API-095", "진료 기록 직접 입력"),
    responses={
        201: example(MEDICAL_VISIT | {"entry_method": "manual"}),
        **error_responses(
            "duplicate_visit",
            "same_visit_choice_required",
            "invalid_status",
            access="OWNER",
            writes=True,
            idempotent=True,
        ),
    },
)
def create_medical_visit(
    pet_id: uuid.UUID, body: MedicalVisitCreate, idempotency_key: IdempotencyKeyHeader
) -> MedicalVisit:
    return MedicalVisit.model_validate(MEDICAL_VISIT | {"entry_method": "manual"})


@router.post(
    "/medical-documents",
    status_code=202,
    response_model=MedicalDocument,
    summary=stub_summary("API-052", "진료 문서 올리기"),
    responses={
        202: example(MEDICAL_DOCUMENT),
        **error_responses(
            "consent_required",
            "file_too_large",
            "unsupported_file_type",
            access="OWNER",
            writes=True,
            idempotent=True,
        ),
    },
)
def upload_medical_document(
    pet_id: uuid.UUID,
    file: Annotated[UploadFile, File(description="JPEG·PNG·WebP, 최대 10MB")],
    conversation_id: Annotated[uuid.UUID, Form(description="문서를 보낸 대화")],
    consent: Annotated[bool, Form(description="가린 이미지를 외부 AI로 보내는 데 동의")],
    idempotency_key: IdempotencyKeyHeader,
) -> MedicalDocument:
    if not consent:
        raise ApiError("consent_required")
    return MedicalDocument.model_validate(MEDICAL_DOCUMENT)


@router.get(
    "/medical-documents/{document_id}",
    response_model=MedicalDocument,
    summary=stub_summary("API-053", "진료 문서 처리 조회"),
    responses={200: example(MEDICAL_DOCUMENT), **error_responses(access="OWNER")},
)
def read_medical_document(pet_id: uuid.UUID, document_id: uuid.UUID) -> MedicalDocument:
    return MedicalDocument.model_validate(MEDICAL_DOCUMENT)


@router.post(
    "/medical-documents/{document_id}/masking-confirmation",
    status_code=202,
    response_model=MedicalDocument,
    summary=stub_summary("API-054", "개인정보 확인 후 계속"),
    responses={
        202: example(MEDICAL_DOCUMENT),
        **error_responses(
            "invalid_status",
            "file_too_large",
            "unsupported_file_type",
            access="OWNER",
            writes=True,
        ),
    },
)
def confirm_masking(
    pet_id: uuid.UUID,
    document_id: uuid.UUID,
    file: Annotated[
        UploadFile | None, File(description="다시 가리거나 찍은 이미지. 없으면 서버가 더 가린다")
    ] = None,
) -> MedicalDocument:
    return MedicalDocument.model_validate(MEDICAL_DOCUMENT)


@router.post(
    "/medical-documents/{document_id}/approval",
    status_code=201,
    response_model=MedicalVisit,
    summary=stub_summary("API-055", "진료 문서 승인"),
    responses={
        201: example(MEDICAL_VISIT),
        **error_responses(
            "duplicate_visit",
            "same_visit_choice_required",
            "invalid_status",
            access="OWNER",
            writes=True,
            idempotent=True,
        ),
    },
)
def approve_medical_document(
    pet_id: uuid.UUID,
    document_id: uuid.UUID,
    body: MedicalApproval,
    idempotency_key: IdempotencyKeyHeader,
) -> MedicalVisit:
    return MedicalVisit.model_validate(MEDICAL_VISIT)


@router.delete(
    "/medical-documents/{document_id}",
    status_code=204,
    summary=stub_summary("API-056", "진료 문서 취소"),
    responses=error_responses("invalid_status", access="OWNER", writes=True),
)
def cancel_medical_document(pet_id: uuid.UUID, document_id: uuid.UUID) -> None:
    return None
