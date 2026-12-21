"""진료 문서 처리 (API-052~056, 095의 문서 정리).

순서: 동의 → 임시 저장 → 서버 안에서 가리기 → 남은 개인정보 검사 → 가린 이미지만 외부 AI로
추출 → 초안 → 보호자 검토 → 승인. 검사에서 위험이 남으면 동의했어도 외부로 보내지 않고
needs_confirmation에서 멈춘다. 원본과 가린 이미지는 초안이 생기면 바로, 처리가 멈춰도
1시간(expires_at) 안에 지운다. 처리가 끝나면 초안도 지운다.
"""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from app.ai.schemas import RawDocumentImage
from app.auth.models import User
from app.chat.models import Conversation, Message, MessageAttachment
from app.chat.replies import add_reply
from app.chat.schemas import Card, CardDetail
from app.core.errors import ApiError
from app.core.ids import uuid7
from app.core.jobs import JobContext, JobHandler, enqueue, enqueue_file_delete
from app.core.schemas import Ref
from app.core.storage import FileStorage
from app.feed.images import clean_image
from app.health import schemas, visits
from app.health.models import MedicalVisit, TempDocument
from app.pets.models import Pet

# 정리 작업이 10분마다 돌므로 50분으로 잡아, 늦어도 1시간 안에 지워지게 한다.
KEEP_FOR = timedelta(minutes=50)
JOB_TYPE = "medical_document"
SENT_TEXT = "진료 문서를 보냈어요"
_IN_PROGRESS = ("uploaded", "processing")
_OPEN = (*_IN_PROGRESS, "needs_confirmation", "review")
_VISIT_TYPES = {
    "consultation": "진료",
    "test": "검사",
    "prescription": "처방",
    "vaccination": "접종",
}


# --- 공통 ---


def _owned(
    session: Session, pet: Pet, document_id: uuid.UUID, *, lock: bool = False
) -> TempDocument:
    query = select(TempDocument).where(
        TempDocument.id == document_id, TempDocument.pet_id == pet.id
    )
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    document = session.scalar(query)
    if document is None:
        raise ApiError("not_found")
    return document


def _file_key(user_id: uuid.UUID, suffix: str = "") -> str:
    return f"temp/{user_id}/{uuid7()}{suffix}.jpg"


def _delete_files(document: TempDocument, storage: FileStorage) -> None:
    """파일을 먼저 지우고 경로를 비운다. 지우다 실패하면 경로가 남아 정리 작업이 다시 한다."""
    for key in (document.storage_key, document.masked_storage_key):
        if key:
            storage.delete(key)
    document.storage_key = None
    document.masked_storage_key = None


def _finish(
    document: TempDocument, storage: FileStorage, status: str, error_code: str | None = None
) -> None:
    """원본, 가린 이미지, 초안을 지우고 처리를 끝낸다(ck_temp_documents_disposed)."""
    _delete_files(document, storage)
    document.draft = None
    document.status = status
    document.error_code = error_code
    document.disposed_at = datetime.now(UTC)


def _unresolved(document: TempDocument) -> list[str]:
    if document.status != "needs_confirmation" or not document.draft:
        return []
    return list(document.draft.get("unresolved_labels", []))


def document_view(session: Session, pet: Pet, document: TempDocument) -> schemas.MedicalDocument:
    draft, duplicates, same_visit = None, [], []
    if document.status == "review" and document.draft:
        draft = schemas.MedicalDraft.model_validate(
            {k: v for k, v in document.draft.items() if k != "unresolved_labels"}
        )
        if draft.visited_on:
            duplicates = [
                Ref(type="medical_visit", id=row.id, date=row.visited_on)
                for row in visits.duplicate_visits(
                    session, pet, draft.visited_on, draft.hospital_name
                )
            ]
            same_visit = [
                Ref(type="activity", id=row.id, date=row.occurred_on)
                for row in visits.same_day_vet_activities(session, pet, draft.visited_on)
            ]
    return schemas.MedicalDocument(
        id=document.id,
        status=document.status,
        masked_count=document.masked_count,
        unresolved_labels=_unresolved(document),
        draft=draft,
        duplicate_visits=duplicates,
        same_visit_activities=same_visit,
        medical_visit_id=document.medical_visit_id,
        error_code=document.error_code,
        expires_at=document.expires_at,
    )


# --- 올리기 (API-052) ---


def upload(
    session: Session,
    user: User,
    pet: Pet,
    data: bytes,
    conversation_id: uuid.UUID,
    storage: FileStorage,
    saved_keys: list[str],
) -> schemas.MedicalDocument:
    """run_once 안에서 부른다. 저장한 파일 경로를 saved_keys에 적어 실패하면 지우게 한다."""
    image = clean_image(data)  # 형식 확인, 위치·기기 정보 제거
    conversation = session.scalar(
        select(Conversation)
        .where(Conversation.id == conversation_id, Conversation.pet_id == pet.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if conversation is None:
        raise ApiError("not_found")
    now = datetime.now(UTC)
    key = _file_key(pet.user_id)
    saved_keys.append(key)
    storage.save(key, image.original)
    document = TempDocument(
        user_id=pet.user_id,
        pet_id=pet.id,
        kind="medical_document",
        status="uploaded",
        storage_key=key,
        mime_type="image/jpeg",
        consented_at=now,
        expires_at=now + KEEP_FOR,
    )
    session.add(document)
    # 대화에는 문서를 보냈다는 글만 남긴다. 이미지와 문서 내용은 남기지 않는다.
    message = Message(
        conversation_id=conversation.id,
        role="user",
        content=SENT_TEXT,
        input_source="text",
        created_at=now,
    )
    session.add(message)
    session.flush()
    session.add(
        MessageAttachment(message_id=message.id, kind="document", temp_document_id=document.id)
    )
    conversation.last_message_at = now
    enqueue(session, JOB_TYPE, {"temp_document_id": str(document.id)}, pet.user_id)
    return document_view(session, pet, document)


def read(session: Session, pet: Pet, document_id: uuid.UUID) -> schemas.MedicalDocument:
    return document_view(session, pet, _owned(session, pet, document_id))


# --- 개인정보 확인 후 계속 (API-054) ---


def continue_masking(
    session: Session,
    pet: Pet,
    document_id: uuid.UUID,
    data: bytes | None,
    storage: FileStorage,
) -> schemas.MedicalDocument:
    """새 이미지가 오면 이전 이미지를 지우고 처음부터, 없으면 남은 부분을 더 가린다."""
    document = _owned(session, pet, document_id, lock=True)
    if document.status != "needs_confirmation":
        raise ApiError("invalid_status")
    labels = _unresolved(document)
    new_key = None
    if data is not None:
        image = clean_image(data)
        new_key = _file_key(pet.user_id)
        storage.save(new_key, image.original)
        labels = []
    try:
        if new_key:
            _delete_files(document, storage)
            document.storage_key = new_key
        document.status = "processing"
        document.draft = None
        payload = {"temp_document_id": str(document.id), "labels": labels}
        enqueue(session, JOB_TYPE, payload, pet.user_id)
        session.commit()
    except BaseException:
        session.rollback()
        if new_key:
            storage.delete(new_key)
        raise
    return document_view(session, pet, document)


# --- 취소 (API-056) ---


def cancel(session: Session, pet: Pet, document_id: uuid.UUID, storage: FileStorage) -> None:
    document = _owned(session, pet, document_id, lock=True)
    if document.status not in _OPEN:
        raise ApiError("invalid_status")
    _finish(document, storage, "cancelled")
    session.commit()


# --- 승인 (API-055)과 직접 입력 (API-095) ---


def _conversation_of(session: Session, document: TempDocument) -> Conversation | None:
    return session.scalar(
        select(Conversation)
        .join(Message, Message.conversation_id == Conversation.id)
        .join(MessageAttachment, MessageAttachment.message_id == Message.id)
        .where(MessageAttachment.temp_document_id == document.id)
    )


def _saved_card(visit: MedicalVisit) -> Card:
    details = [CardDetail(label="진료일", value=visit.visited_on.isoformat(), badge=None)]
    details.append(CardDetail(label="병원", value=visit.hospital_name or "미기록", badge=None))
    details.append(CardDetail(label="구분", value=_VISIT_TYPES[visit.visit_type], badge=None))
    return Card(
        kind="saved",
        title="진료 기록을 저장했어요",
        body=None,
        target=Ref(type="medical_visit", id=visit.id, date=visit.visited_on),
        target_deleted=False,
        details=details,
        post_ids=[],
        photo_upload_id=None,
        actions=[],
    )


def _close_with_visit(
    session: Session, document: TempDocument, visit: MedicalVisit, storage: FileStorage
) -> None:
    _finish(document, storage, "completed")
    document.medical_visit_id = visit.id
    conversation = _conversation_of(session, document)
    if conversation:
        add_reply(session, conversation, [_saved_card(visit)], datetime.now(UTC))
    session.flush()


def approve(
    session: Session,
    user: User,
    pet: Pet,
    document_id: uuid.UUID,
    body: schemas.MedicalApproval,
    storage: FileStorage,
) -> schemas.MedicalVisit:
    """초안이 아니라 요청에 담긴 값을 저장한다. run_once 안에서 부른다."""
    document = _owned(session, pet, document_id, lock=True)
    if document.status != "review":
        raise ApiError("invalid_status")
    visit = visits.save_visit(session, user, pet, body, "extracted")
    _close_with_visit(session, document, visit, storage)
    return visits.visit_view(session, visit)


def create_manual(
    session: Session,
    user: User,
    pet: Pet,
    body: schemas.MedicalVisitCreate,
    storage: FileStorage,
) -> schemas.MedicalVisit:
    """외부 AI를 부르지 않는다. 문서에서 넘어왔으면 그 문서를 지우고 끝낸다."""
    document = None
    if body.document_id:
        document = _owned(session, pet, body.document_id, lock=True)
        if document.status not in _OPEN:
            raise ApiError("invalid_status")
    visit = visits.save_visit(session, user, pet, body, "manual")
    if document:
        _close_with_visit(session, document, visit, storage)
    return visits.visit_view(session, visit)


# --- 백그라운드 처리 ---


def _job_document(
    session: Session, payload: dict[str, Any], *, lock: bool = False
) -> TempDocument | None:
    """처리 중인 문서만 준다. 그사이 취소했거나 만료됐으면 None."""
    query = select(TempDocument).where(TempDocument.id == uuid.UUID(payload["temp_document_id"]))
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    document = session.scalar(query)
    return document if document and document.status in _IN_PROGRESS else None


def _process(session: Session, payload: dict[str, Any], context: JobContext) -> None:
    document = _job_document(session, payload)
    if document is None or document.storage_key is None:
        return
    if document.consented_at is None:  # 동의 없이는 외부로 보내지 않는다.
        _finish(document, context.storage, "failed", "consent_required")
        return
    ai, storage = context.ai, context.storage
    raw = RawDocumentImage(image=storage.read(document.storage_key), mime_type=document.mime_type)
    masking = ai.document_masker.mask(raw, payload.get("labels", []))
    check = ai.privacy_checker.check(masking.masked)

    if not check.is_safe:
        document = _job_document(session, payload, lock=True)
        if document is None:
            return
        # 보호자가 더 가리거나 직접 입력할 때까지 가린 이미지를 임시로 둔다.
        masked_key = _file_key(document.user_id, "-masked")
        storage.save(masked_key, masking.masked.image)
        if document.masked_storage_key:
            storage.delete(document.masked_storage_key)
        document.masked_storage_key = masked_key
        document.masked_count = masking.masked_count
        document.draft = {"unresolved_labels": check.unresolved_labels}
        document.status = "needs_confirmation"
        return

    # 검사를 통과한 가린 이미지만 외부 AI로 보낸다. 원본은 보내지 않는다.
    extraction = ai.medical_extractor.extract(masking.masked)
    document = _job_document(session, payload, lock=True)
    if document is None:
        return
    _delete_files(document, storage)  # 초안이 생기면 원본과 가린 이미지는 바로 지운다.
    draft = schemas.MedicalDraft(
        visited_on=extraction.visited_on,
        hospital_name=extraction.hospital_name,
        visit_type=extraction.visit_type,
        summary=extraction.summary,
        items=[schemas.MedicalItem(**item.model_dump()) for item in extraction.items],
        document_type=extraction.document_type,
        weight_kg=extraction.weight_kg,
        uncertain=extraction.uncertain,
    )
    document.draft = draft.model_dump(mode="json") | {"unresolved_labels": []}
    document.masked_count = masking.masked_count
    document.status = "review"


def _give_up(session: Session, payload: dict[str, Any]) -> None:
    """끝까지 실패하면 파일 삭제 작업을 넣고 처리를 끝낸다. 보호자는 직접 입력할 수 있다."""
    document = _job_document(session, payload, lock=True)
    if document is None:
        return
    keys = [key for key in (document.storage_key, document.masked_storage_key) if key]
    enqueue_file_delete(session, keys, document.user_id)
    document.storage_key = document.masked_storage_key = None
    document.draft = None
    document.status = "failed"
    document.error_code = "ocr_failed"
    document.disposed_at = datetime.now(UTC)


MEDICAL_DOCUMENT = JobHandler(run=_process, give_up=_give_up)


def expire(engine: Engine, storage: FileStorage) -> int:
    """끝내지 않고 1시간이 지난 문서의 원본, 가린 이미지, 초안을 지운다."""
    count = 0
    with Session(engine) as session:
        while document := session.scalar(
            select(TempDocument)
            .where(
                TempDocument.disposed_at.is_(None),
                TempDocument.status.in_(_OPEN),
                TempDocument.expires_at <= func.now(),
            )
            .limit(1)
            .with_for_update(skip_locked=True)
        ):
            _finish(document, storage, "expired")
            session.commit()
            count += 1
    return count
