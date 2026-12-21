"""진료 문서 처리와 진료 기록 테스트 (API-049, 052~056, 095)."""

import io
import uuid
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from PIL import Image
from sqlalchemy import Engine, func, select, update
from sqlalchemy.orm import Session

from app.activities.models import Activity
from app.ai.fakes import FakeMedicalDocumentExtractor, FakePrivacyChecker, fake_ai_services
from app.ai.interfaces import AiServices
from app.ai.schemas import MaskedDocumentImage, MedicalExtraction
from app.core import jobs
from app.core.jobs import JobContext
from app.core.models import Job
from app.core.storage import LocalStorage
from app.health import documents
from app.health.models import MedicalVisit, TempDocument, WeightMeasurement
from app.stats import service as stats_service
from app.worker import run_pending
from tests.conftest import Member

VISIT_DAY = date(2026, 11, 15)  # 가짜 추출기가 읽는 진료일
TODAY = date(2026, 11, 18)


def _image() -> bytes:
    output = io.BytesIO()
    Image.new("RGB", (80, 120), (250, 250, 250)).save(output, "JPEG")
    return output.getvalue()


DOCUMENT = _image()


class CountingExtractor(FakeMedicalDocumentExtractor):
    """외부 AI를 몇 번 불렀는지 센다."""

    def __init__(self) -> None:
        self.calls = 0

    def extract(self, masked: MaskedDocumentImage) -> MedicalExtraction:
        self.calls += 1
        return super().extract(masked)


@pytest.fixture(autouse=True)
def no_leftover_jobs(db: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    db.execute(update(Job).where(Job.status.in_(["queued", "running"])).values(status="failed"))
    db.commit()
    monkeypatch.setattr(jobs, "RETRY_AFTER", timedelta(0))
    monkeypatch.setattr(stats_service, "today_kst", lambda: TODAY)


@pytest.fixture
def extractor() -> CountingExtractor:
    return CountingExtractor()


@pytest.fixture
def work(engine: Engine, storage: LocalStorage, extractor: CountingExtractor) -> Callable[..., int]:
    def run(ai: AiServices | None = None) -> int:
        services = ai or replace(fake_ai_services(), medical_extractor=extractor)
        return run_pending(engine, JobContext(ai=services, storage=storage))

    return run


def _risky(extractor: CountingExtractor) -> AiServices:
    checker = FakePrivacyChecker(["주소로 보이는 글자"])
    return replace(fake_ai_services(), privacy_checker=checker, medical_extractor=extractor)


def _upload(member: Member, talk: str, *, consent: bool = True, key: uuid.UUID | None = None):
    path = f"/pets/{member.pet_id}/medical-documents"
    data = {"conversation_id": talk, "consent": str(consent).lower()}
    return member.send("POST", path, key=key, files=[("file", ("doc.jpg", DOCUMENT))], data=data)


def _doc(member: Member, document_id: str) -> dict[str, Any]:
    response = member.get(f"/pets/{member.pet_id}/medical-documents/{document_id}")
    assert response.status_code == 200, response.text
    return response.json()


def _uploaded(member: Member, work: Callable[..., int], ai: AiServices | None = None) -> str:
    talk = member.talk()
    response = _upload(member, talk)
    assert response.status_code == 202, response.text
    assert response.json()["status"] == "uploaded"
    work(ai)
    return response.json()["id"]


def _approval(**changes: Any) -> dict[str, Any]:
    body = {
        "visited_on": VISIT_DAY.isoformat(),
        "hospital_name": "튼튼동물병원",
        "visit_type": "vaccination",
        "summary": "종합백신 2차 접종",
        "items": [{"category": "vaccination", "name": "DHPPL 2차"}],
        "document_type": "diagnosis",
        "weight_kg": 4.1,
    }
    return body | changes


def _approve(member: Member, document_id: str, key: uuid.UUID | None = None, **changes: Any):
    path = f"/pets/{member.pet_id}/medical-documents/{document_id}/approval"
    return member.post(path, _approval(**changes), key)


def _manual(member: Member, key: uuid.UUID | None = None, **changes: Any):
    return member.post(f"/pets/{member.pet_id}/medical-visits", _approval(**changes), key)


def _vet_count(member: Member) -> int:
    stats = member.get(f"/pets/{member.pet_id}/stats", period="month", date="2026-11-15").json()
    return stats["counts"]["vet"] if stats["counts"] else 0


def _add_vet(db: Session, member: Member, day: date = VISIT_DAY) -> Activity:
    user_id = uuid.UUID(member.get("/me").json()["id"])
    activity = Activity(
        user_id=user_id,
        pet_id=uuid.UUID(member.pet_id),
        activity_type="vet",
        title="병원 방문",
        raw_text="병원 다녀왔어",
        occurred_on=day,
        date_source="user",
        posted_at=datetime.now(UTC),
        input_source="text",
    )
    db.add(activity)
    db.commit()
    return activity


def _row(db: Session, document_id: str) -> TempDocument:
    db.expire_all()
    row = db.get(TempDocument, uuid.UUID(document_id))
    assert row is not None
    return row


# --- 올리기와 처리 ---


def test_document_becomes_a_draft_and_files_are_removed(
    member: Member, work: Callable[..., int], db: Session, storage: LocalStorage
):
    document_id = _uploaded(member, work)
    document = _doc(member, document_id)
    assert document["status"] == "review"
    assert document["draft"]["visited_on"] == VISIT_DAY.isoformat()
    assert document["draft"]["uncertain"] == ["hospital_name"]
    assert document["masked_count"] == 2
    row = _row(db, document_id)
    assert row.storage_key is None and row.masked_storage_key is None
    assert not list((storage._root / "temp").rglob("*.jpg"))


def test_without_consent_nothing_is_saved(member: Member, db: Session):
    before = db.scalar(select(func.count()).select_from(TempDocument))
    response = _upload(member, member.talk(), consent=False)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "consent_required"
    assert db.scalar(select(func.count()).select_from(TempDocument)) == before


def test_chat_shows_only_that_a_document_was_sent(member: Member, work: Callable[..., int]):
    talk = member.talk()
    _upload(member, talk)
    messages = member.get(f"/conversations/{talk}/messages").json()["items"]
    assert [message["content"] for message in messages] == [documents.SENT_TEXT]


def test_bad_file_is_refused(member: Member):
    path = f"/pets/{member.pet_id}/medical-documents"
    data = {"conversation_id": member.talk(), "consent": "true"}
    response = member.send("POST", path, files=[("file", ("a.jpg", b"not an image"))], data=data)
    assert response.status_code == 415


def test_same_upload_is_saved_once(member: Member, db: Session):
    talk, key = member.talk(), uuid.uuid4()
    first, second = _upload(member, talk, key=key), _upload(member, talk, key=key)
    assert first.json()["id"] == second.json()["id"]


# --- 개인정보가 남은 문서 ---


def test_risky_document_is_never_sent_out(
    member: Member, work: Callable[..., int], extractor: CountingExtractor, db: Session
):
    document_id = _uploaded(member, work, _risky(extractor))
    document = _doc(member, document_id)
    assert document["status"] == "needs_confirmation"
    assert document["unresolved_labels"] == ["주소로 보이는 글자"]
    assert document["draft"] is None

    # 더 가려 달라고 해도 위험이 남으면 그대로 멈춘다.
    path = f"/pets/{member.pet_id}/medical-documents/{document_id}/masking-confirmation"
    assert member.send("POST", path).status_code == 202
    work(_risky(extractor))
    assert _doc(member, document_id)["status"] == "needs_confirmation"
    assert extractor.calls == 0


def test_new_masked_image_continues(
    member: Member, work: Callable[..., int], extractor: CountingExtractor, db: Session
):
    document_id = _uploaded(member, work, _risky(extractor))
    old_key = _row(db, document_id).storage_key
    path = f"/pets/{member.pet_id}/medical-documents/{document_id}/masking-confirmation"
    response = member.send("POST", path, files=[("file", ("new.jpg", DOCUMENT))])
    assert response.status_code == 202
    assert response.json()["status"] == "processing"
    assert _row(db, document_id).storage_key != old_key
    work()
    assert _doc(member, document_id)["status"] == "review"
    assert extractor.calls == 1


def test_masking_confirmation_needs_the_right_status(member: Member, work: Callable[..., int]):
    document_id = _uploaded(member, work)
    path = f"/pets/{member.pet_id}/medical-documents/{document_id}/masking-confirmation"
    assert member.send("POST", path).json()["error"]["code"] == "invalid_status"


def test_manual_entry_after_risky_document(
    member: Member, work: Callable[..., int], extractor: CountingExtractor, db: Session
):
    document_id = _uploaded(member, work, _risky(extractor))
    response = _manual(member, document_id=document_id)
    assert response.status_code == 201, response.text
    assert response.json()["entry_method"] == "manual"
    row = _row(db, document_id)
    assert (row.status, row.storage_key, row.masked_storage_key, row.draft) == (
        "completed",
        None,
        None,
        None,
    )
    assert extractor.calls == 0


# --- 승인과 병원 방문 횟수 ---


def test_document_alone_counts_once(member: Member, work: Callable[..., int], db: Session):
    document_id = _uploaded(member, work)
    assert _vet_count(member) == 0  # 승인 전에는 세지 않는다.
    response = _approve(member, document_id)
    assert response.status_code == 201, response.text
    visit = response.json()
    assert visit["entry_method"] == "extracted"
    assert visit["activity"]["date"] == VISIT_DAY.isoformat()
    assert _vet_count(member) == 1
    row = _row(db, document_id)
    assert (row.status, row.draft, str(row.medical_visit_id)) == ("completed", None, visit["id"])
    weight = db.scalar(
        select(WeightMeasurement).where(WeightMeasurement.pet_id == uuid.UUID(member.pet_id))
    )
    assert weight is not None and (weight.source, str(weight.medical_visit_id)) == (
        "document",
        visit["id"],
    )


def test_chat_visit_and_document_count_once(member: Member, work: Callable[..., int], db: Session):
    activity = _add_vet(db, member)
    document_id = _uploaded(member, work)
    candidates = _doc(member, document_id)["same_visit_activities"]
    assert [ref["id"] for ref in candidates] == [str(activity.id)]

    asked = _approve(member, document_id)
    assert asked.status_code == 409
    assert asked.json()["error"]["code"] == "same_visit_choice_required"
    assert asked.json()["error"]["details"][0]["reason"] == str(activity.id)

    saved = _approve(member, document_id, visit_choice="same_visit", activity_id=str(activity.id))
    assert saved.status_code == 201, saved.text
    assert saved.json()["activity"]["id"] == str(activity.id)
    assert _vet_count(member) == 1


def test_new_visit_on_the_same_day_counts_twice(
    member: Member, work: Callable[..., int], db: Session
):
    _add_vet(db, member)
    document_id = _uploaded(member, work)
    assert _approve(member, document_id, visit_choice="new_visit").status_code == 201
    assert _vet_count(member) == 2


def test_retrying_approval_adds_nothing(member: Member, work: Callable[..., int], db: Session):
    document_id, key = _uploaded(member, work), uuid.uuid4()
    first, second = _approve(member, document_id, key), _approve(member, document_id, key)
    assert first.json() == second.json()
    assert _vet_count(member) == 1
    again = _approve(member, document_id)  # 새 키로 다시 보내도 이미 끝난 문서이다.
    assert again.json()["error"]["code"] == "invalid_status"
    assert _vet_count(member) == 1


def test_duplicate_visit_needs_acknowledgement(member: Member, work: Callable[..., int]):
    assert _manual(member).status_code == 201
    document_id = _uploaded(member, work)
    refused = _approve(member, document_id, visit_choice="new_visit")
    assert refused.json()["error"]["code"] == "duplicate_visit"
    assert len(_doc(member, document_id)["duplicate_visits"]) == 0  # 초안은 병원 이름을 모른다.
    accepted = _approve(member, document_id, visit_choice="new_visit", acknowledge_duplicate=True)
    assert accepted.status_code == 201


def test_approval_needs_review_status(
    member: Member, work: Callable[..., int], extractor: CountingExtractor
):
    document_id = _uploaded(member, work, _risky(extractor))
    assert _approve(member, document_id).json()["error"]["code"] == "invalid_status"


def test_activity_of_another_member_is_404(
    member: Member, new_member: Callable[..., Member], work: Callable[..., int], db: Session
):
    other = new_member()
    activity = _add_vet(db, other)
    document_id = _uploaded(member, work)
    response = _approve(
        member, document_id, visit_choice="same_visit", activity_id=str(activity.id)
    )
    assert response.status_code == 404


# --- 직접 입력, 취소, 만료 ---


def test_manual_entry_works_without_ai(member: Member, db: Session):
    jobs_before = db.scalar(select(func.count()).select_from(Job))
    response = _manual(member, weight_kg=None)
    assert response.status_code == 201, response.text
    assert response.json()["entry_method"] == "manual"
    assert db.scalar(select(func.count()).select_from(Job)) == jobs_before  # AI 작업 없음
    assert _vet_count(member) == 1
    visits = member.get(f"/pets/{member.pet_id}/medical-visits").json()
    assert [visit["id"] for visit in visits["items"]] == [response.json()["id"]]


def test_visit_list_is_paged(member: Member):
    for day in (1, 2, 3):
        _manual(member, visited_on=f"2026-11-0{day}", weight_kg=None)
    first = member.get(f"/pets/{member.pet_id}/medical-visits", limit=2).json()
    rest = member.get(
        f"/pets/{member.pet_id}/medical-visits", limit=2, cursor=first["next_cursor"]
    ).json()
    days = [visit["visited_on"] for visit in first["items"] + rest["items"]]
    assert days == ["2026-11-03", "2026-11-02", "2026-11-01"]
    assert rest["next_cursor"] is None


def test_cancel_removes_files_and_draft(
    member: Member, work: Callable[..., int], extractor: CountingExtractor, db: Session
):
    document_id = _uploaded(member, work, _risky(extractor))
    path = f"/pets/{member.pet_id}/medical-documents/{document_id}"
    assert member.send("DELETE", path).status_code == 204
    row = _row(db, document_id)
    assert (row.status, row.storage_key, row.masked_storage_key, row.draft) == (
        "cancelled",
        None,
        None,
        None,
    )
    assert member.send("DELETE", path).json()["error"]["code"] == "invalid_status"


def test_unfinished_document_expires(
    member: Member,
    work: Callable[..., int],
    extractor: CountingExtractor,
    engine: Engine,
    db: Session,
    storage: LocalStorage,
):
    document_id = _uploaded(member, work, _risky(extractor))
    db.execute(
        update(TempDocument)
        .where(TempDocument.id == uuid.UUID(document_id))
        .values(expires_at=func.now() - timedelta(minutes=1))
    )
    db.commit()
    assert documents.expire(engine, storage) >= 1
    row = _row(db, document_id)
    assert (row.status, row.storage_key, row.masked_storage_key) == ("expired", None, None)
    assert row.disposed_at is not None


def test_failed_processing_ends_without_files(
    member: Member, work: Callable[..., int], db: Session
):
    class Broken(FakeMedicalDocumentExtractor):
        def extract(self, masked: MaskedDocumentImage) -> MedicalExtraction:
            raise RuntimeError("down")

    document_id = _uploaded(member, work, replace(fake_ai_services(), medical_extractor=Broken()))
    row = _row(db, document_id)
    assert (row.status, row.error_code, row.storage_key) == ("failed", "ocr_failed", None)
    work()  # 남은 파일 삭제 작업


def test_document_of_another_member_is_404(
    member: Member, new_member: Callable[..., Member], work: Callable[..., int]
):
    document_id = _uploaded(member, work)
    other = new_member()
    path = f"/pets/{other.pet_id}/medical-documents/{document_id}"
    assert other.get(path).status_code == 404
    assert other.send("DELETE", path).status_code == 404
    response = other.post(
        f"/pets/{other.pet_id}/medical-visits", _approval(document_id=document_id)
    )
    assert response.status_code == 404
    assert _doc(member, document_id)["status"] == "review"


def test_other_conversation_is_404(member: Member, new_member: Callable[..., Member]):
    other = new_member()
    assert _upload(member, other.talk()).status_code == 404


def test_visit_on_future_date_is_refused(member: Member):
    future = (date.today() + timedelta(days=3)).isoformat()
    assert _manual(member, visited_on=future).status_code == 400


def test_visits_keep_approved_values(member: Member, work: Callable[..., int], db: Session):
    document_id = _uploaded(member, work)
    response = _approve(member, document_id, hospital_name=None, summary="보호자가 고친 요약")
    visit = db.get(MedicalVisit, uuid.UUID(response.json()["id"]))
    assert visit is not None and (visit.hospital_name, visit.summary) == (
        None,
        "보호자가 고친 요약",
    )


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"visit_choice": "same_visit", "activity_id": None}, "activity_id"),
        ({"weight_kg": 151}, "weight_kg"),
    ],
)
def test_bad_approval_is_400(
    change: dict[str, Any], field: str, member: Member, work: Callable[..., int]
):
    response = _approve(member, _uploaded(member, work), **change)
    assert response.status_code == 400, response.text
    assert response.json()["error"]["code"] == "validation_error"
    assert field in {detail["field"] for detail in response.json()["error"]["details"]}
