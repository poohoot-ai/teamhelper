"""파일 저장소와 임시 파일 정리 테스트 (FR-023, NFR-007)."""

import os
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import Engine, update
from sqlalchemy.orm import Session

from app import worker
from app.ai.fakes import FakeMedicalDocumentExtractor, FakePrivacyChecker, fake_ai_services
from app.ai.schemas import MaskedDocumentImage, MedicalExtraction
from app.core import jobs
from app.core.jobs import JobContext
from app.core.models import Job
from app.core.storage import LocalStorage
from app.health import documents
from app.worker import run_pending
from tests.conftest import Member
from tests.test_medical import DOCUMENT

NOW = datetime(2027, 1, 4, 12, 0, tzinfo=UTC)
CUTOFF = NOW - timedelta(minutes=50)


def _files(root: Path, folder: str = "temp") -> list[str]:
    return sorted(path.name for path in (root / folder).rglob("*") if path.is_file())


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path / "files"  # conftest의 storage와 같은 폴더


@pytest.fixture
def put(storage: LocalStorage, root: Path) -> Callable[[str, int], None]:
    """minutes분 전에 저장한 파일을 만든다."""

    def save(key: str, minutes: int) -> None:
        storage.save(key, b"data")
        saved_at = (NOW - timedelta(minutes=minutes)).timestamp()
        os.utime(root / key, (saved_at, saved_at))

    return save


def test_only_old_temp_files_are_deleted(
    storage: LocalStorage, root: Path, put: Callable[[str, int], None]
):
    put("temp/u1/old.jpg", 51)
    put("temp/u2/old-masked.jpg", 600)
    put("temp/u1/new.jpg", 49)
    put("photos/u1/old.jpg", 60 * 24 * 365)
    assert storage.delete_temp_before(CUTOFF) == 2
    assert _files(root) == ["new.jpg"]
    assert _files(root, "photos") == ["old.jpg"]
    assert storage.delete_temp_before(CUTOFF) == 0


def test_half_written_temp_file_is_deleted(storage: LocalStorage, root: Path):
    """쓰다가 서버가 꺼지면 이름을 바꾸기 전의 파일이 남는다."""
    left = root / "temp" / "u1" / "tmpabc_123"
    left.parent.mkdir(parents=True)
    left.write_bytes(b"half")
    os.utime(left, (0, 0))
    assert storage.delete_temp_before(CUTOFF) == 1
    assert _files(root) == []


def test_cleanup_without_temp_folder(storage: LocalStorage):
    assert storage.delete_temp_before(CUTOFF) == 0


def test_temp_link_does_not_reach_other_files(storage: LocalStorage, root: Path):
    storage.save("photos/u1/keep.jpg", b"data")
    os.utime(root / "photos/u1/keep.jpg", (0, 0))
    (root / "temp").mkdir()
    try:
        (root / "temp" / "link").symlink_to(root / "photos", target_is_directory=True)
    except OSError:
        pytest.skip("일반 권한의 Windows에서는 심볼릭 링크를 만들 수 없다")
    storage.delete_temp_before(CUTOFF)
    assert _files(root, "photos") == ["keep.jpg"]


def test_one_stuck_file_does_not_stop_the_cleanup(
    storage: LocalStorage,
    root: Path,
    put: Callable[[str, int], None],
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
):
    for name in ("a", "stuck", "z"):
        put(f"temp/u1/{name}.jpg", 60)
    unlink = Path.unlink

    def refuse(path: Path, missing_ok: bool = False) -> None:
        if path.name == "stuck.jpg":
            raise PermissionError(13, "denied", str(path))
        unlink(path, missing_ok=missing_ok)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "unlink", refuse)
        assert storage.delete_temp_before(CUTOFF) == 2
    assert _files(root) == ["stuck.jpg"]
    assert "PermissionError" in caplog.text and "stuck" not in caplog.text
    assert storage.delete_temp_before(CUTOFF) == 1  # 다음 정리 때 다시 지운다.


def test_worker_cleans_temp_files_even_without_database(
    storage: LocalStorage, root: Path, monkeypatch: pytest.MonkeyPatch
):
    now = datetime.now(UTC)
    for name, minutes in (("old", 51), ("new", 45)):
        storage.save(f"temp/u1/{name}.jpg", b"data")
        saved_at = (now - timedelta(minutes=minutes)).timestamp()
        os.utime(root / f"temp/u1/{name}.jpg", (saved_at, saved_at))
    monkeypatch.setattr(worker, "get_storage", lambda: storage)

    def no_database() -> Engine:
        raise RuntimeError("down")

    monkeypatch.setattr(worker, "get_engine", no_database)
    cleaner = worker.Worker(threads=0)
    waits = iter([False, True])  # 한 번만 정리하고 멈춘다.
    monkeypatch.setattr(cleaner._stop, "wait", lambda seconds: next(waits))
    cleaner._clean()
    assert _files(root) == ["new.jpg"]


# --- 진료 문서 ---


class _Broken(FakeMedicalDocumentExtractor):
    def extract(self, masked: MaskedDocumentImage) -> MedicalExtraction:
        raise RuntimeError("down")


@pytest.fixture
def work(engine: Engine, storage: LocalStorage) -> Callable[..., int]:
    return lambda **ai: run_pending(
        engine, JobContext(ai=replace(fake_ai_services(), **ai), storage=storage)
    )


@pytest.fixture
def clean_jobs(db: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    db.execute(update(Job).where(Job.status.in_(["queued", "running"])).values(status="failed"))
    db.commit()
    monkeypatch.setattr(jobs, "RETRY_AFTER", timedelta(0))


def _upload(member: Member) -> str:
    response = member.send(
        "POST",
        f"/pets/{member.pet_id}/medical-documents",
        files=[("file", ("doc.jpg", DOCUMENT))],
        data={"conversation_id": member.talk(), "consent": "true"},
    )
    assert response.status_code == 202, response.text
    return f"/pets/{member.pet_id}/medical-documents/{response.json()['id']}"


@pytest.mark.usefixtures("clean_jobs")
def test_no_document_file_is_left_after_processing(
    member: Member, work: Callable[..., int], root: Path
):
    _upload(member)
    assert len(_files(root)) == 1 and _files(root, "photos") == []
    work()  # 성공
    assert _files(root) == []

    _upload(member)
    work(medical_extractor=_Broken())  # 끝까지 실패
    assert _files(root) == []

    path = _upload(member)
    work(privacy_checker=FakePrivacyChecker(["이름"]))
    assert len(_files(root)) == 2  # 확인을 기다리는 원본과 가린 이미지
    assert member.send("DELETE", path).status_code == 204  # 취소
    assert _files(root) == []


@pytest.mark.usefixtures("clean_jobs")
def test_file_unknown_to_the_database_is_deleted(
    member: Member,
    work: Callable[..., int],
    storage: LocalStorage,
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    """가린 이미지를 저장한 뒤 작업이 되돌려지면 DB에는 그 파일의 경로가 없다."""
    path = _upload(member)
    with monkeypatch.context() as patch:
        patch.setattr(jobs, "_finish", lambda *args, **values: False)
        work(privacy_checker=FakePrivacyChecker(["이름"]))
    assert member.send("DELETE", path).status_code == 204
    left = _files(root)
    assert len(left) == 1 and left[0].endswith("-masked.jpg")

    assert storage.delete_temp_before(datetime.now(UTC) - documents.KEEP_FOR) == 0
    assert storage.delete_temp_before(datetime.now(UTC) + timedelta(seconds=1)) == 1
    assert _files(root) == []
