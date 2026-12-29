"""사진 업로드, 검수, 그룹 확인, 통합 피드 테스트."""

import io
import uuid
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from PIL import Image
from sqlalchemy import Engine, func, select, update
from sqlalchemy.orm import Session

from app.activities.models import Activity
from app.ai.errors import AiTimeoutError, AiUnavailableError
from app.ai.fakes import FakePhotoGrouper, FakePhotoReviewer, fake_ai_services
from app.ai.interfaces import AiServices
from app.ai.schemas import PhotoGrouping, PhotoInput, PhotoSummary
from app.core import jobs
from app.core.clock import today_kst
from app.core.ids import uuid7
from app.core.jobs import JobContext
from app.core.models import Job
from app.core.storage import LocalStorage
from app.feed import examples, images, schemas
from app.feed.models import FeedPost, Photo, UploadBatch
from app.feed.uploads import delete_expired
from app.health.models import HealthNote, WeightMeasurement
from app.worker import run_pending
from tests.conftest import Member


def _image(width: int = 60, height: int = 40, kind: str = "JPEG", **options: Any) -> bytes:
    output = io.BytesIO()
    Image.new("RGB", (width, height), (200, 120, 40)).save(output, kind, **options)
    return output.getvalue()


PARK, HOME = _image(60, 40), _image(40, 60)  # 가짜 AI는 가로면 산책, 세로면 집으로 본다.


@pytest.fixture(autouse=True)
def no_leftover_jobs(db: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    """다른 테스트가 남긴 작업을 처리하지 않게 하고, 재시도는 기다리지 않는다."""
    db.execute(update(Job).where(Job.status.in_(["queued", "running"])).values(status="failed"))
    db.commit()
    monkeypatch.setattr(jobs, "RETRY_AFTER", timedelta(0))


@pytest.fixture
def work(engine: Engine, storage: LocalStorage) -> Callable[..., int]:
    def run(ai: AiServices | None = None) -> int:
        return run_pending(engine, JobContext(ai=ai or fake_ai_services(), storage=storage))

    return run


def _upload(member: Member, photos: Sequence[bytes], key: uuid.UUID | None = None, **data: str):
    files = [("files", (f"{index}.jpg", photo)) for index, photo in enumerate(photos)]
    path = f"/pets/{member.pet_id}/photo-uploads"
    return member.send("POST", path, key=key, files=files, data=data)


def _send(member: Member, photos: Sequence[bytes], content: str = "") -> tuple[str, str]:
    """화면처럼 사진을 올리고 메시지를 보낸다. (업로드 ID, 대화 ID)를 준다."""
    upload = _upload(member, photos)
    assert upload.status_code == 202, upload.text
    talk = member.talk()
    body = {"content": content, "input_source": "text", "photo_upload_id": upload.json()["id"]}
    reply = member.post(f"/conversations/{talk}/messages", body)
    assert reply.status_code == 200, reply.text
    card = reply.json()["assistant_message"]["cards"][0]
    assert (card["kind"], card["photo_upload_id"]) == ("photo_review", upload.json()["id"])
    return upload.json()["id"], talk


def _read(member: Member, upload_id: str) -> dict[str, Any]:
    return member.get(f"/pets/{member.pet_id}/photo-uploads/{upload_id}").json()


def _feed(member: Member, **params: Any) -> dict[str, Any]:
    return member.get(f"/pets/{member.pet_id}/feed", **params).json()


def _confirm(member: Member, upload_id: str, groups: list[dict], key: uuid.UUID | None = None):
    path = f"/pets/{member.pet_id}/photo-uploads/{upload_id}/confirmation"
    return member.post(path, {"groups": groups}, key)


def _as_input(group: dict[str, Any], **changes: Any) -> dict[str, Any]:
    names = ("photo_ids", "content", "activity_type", "activity_key", "activity_date")
    return {name: group[name] for name in names} | changes


def _count(db: Session, model: type, member: Member) -> int:
    db.rollback()
    return db.scalar(
        select(func.count()).select_from(model).where(model.pet_id == uuid.UUID(member.pet_id))
    )


# --- 올리기 ---


@pytest.mark.parametrize("count", [1, 10])
def test_clear_photos_are_saved_at_once(
    count: int, member: Member, work: Callable[..., int], db: Session
):
    upload_id, talk = _send(member, [PARK] * count, "공원에서 산책했어")
    before = _read(member, upload_id)
    assert (before["status"], before["reviewed_count"], len(before["photos"])) == (
        "reviewing",
        0,
        count,
    )
    assert _count(db, FeedPost, member) == 0

    work()
    upload = _read(member, upload_id)
    assert (upload["status"], upload["reviewed_count"], upload["groups"]) == (
        "completed",
        count,
        [],
    )
    post = _feed(member)["items"][0]
    assert [ref["id"] for ref in upload["feed_posts"]] == [post["id"]]
    assert [photo["position"] for photo in post["photos"]] == list(range(1, count + 1))
    assert [photo["id"] for photo in post["photos"]] == [p["id"] for p in upload["photos"]]
    assert (post["content"], post["activity_date_source"]) == (
        "공원에서 산책했어",
        "posting_default",
    )
    assert _count(db, Activity, member) == 1

    last = member.get(f"/conversations/{talk}/messages").json()["items"][0]
    assert [card["kind"] for card in last["cards"]] == ["saved", "follow_up"]
    member.say(talk, "30분")
    db.rollback()
    activity = db.scalar(select(Activity).where(Activity.pet_id == member.pet_id))
    assert activity.description == "30분"


def test_eleven_photos_are_refused(member: Member, db: Session, storage: LocalStorage):
    response = _upload(member, [PARK] * 11)
    assert response.status_code == 400
    assert response.json()["error"]["details"][0]["field"] == "files"
    assert _count(db, Photo, member) == 0


def test_photos_alone_make_no_activity(member: Member, work: Callable[..., int], db: Session):
    _send(member, [PARK])
    work()
    assert (_count(db, FeedPost, member), _count(db, Activity, member)) == (1, 0)
    post = _feed(member)["items"][0]
    assert (post["content"], post["activity"]) == (None, None)


@pytest.mark.parametrize(
    ("bad", "status", "code"),
    [
        (b"not an image", 415, "unsupported_file_type"),
        (_image(kind="GIF"), 415, "unsupported_file_type"),
        (PARK[:200], 415, "unsupported_file_type"),
        (b"0" * (images.MAX_BYTES + 1), 413, "file_too_large"),
    ],
    ids=["text", "gif", "cut", "large"],
)
def test_one_bad_file_saves_nothing(
    bad: bytes, status: int, code: str, member: Member, db: Session, tmp_path: Path
):
    response = _upload(member, [PARK, bad])
    assert (response.status_code, response.json()["error"]["code"]) == (status, code)
    assert _count(db, UploadBatch, member) == _count(db, Photo, member) == 0
    assert not [path for path in (tmp_path / "files").rglob("*") if path.is_file()]


def test_location_and_device_are_removed(member: Member):
    exif = Image.Exif()
    exif[0x010F] = "SecretCamera"
    exif[0x0112] = 6  # 90도 돌려 찍은 사진
    exif.get_ifd(0x8825)[1] = "N"
    photo = _upload(member, [_image(60, 40, exif=exif, comment=b"SecretNote")]).json()["photos"][0]
    assert (photo["width"], photo["height"]) == (40, 60)
    for url in (photo["image_url"], photo["thumbnail_url"]):
        response = member.client.get(url)
        assert response.headers["content-type"] == "image/jpeg"
        assert response.headers["cache-control"] == "private"
        assert b"Secret" not in response.content
        with Image.open(io.BytesIO(response.content)) as image:
            assert not image.getexif() and "comment" not in image.info
            assert image.size == (40, 60)


@pytest.mark.parametrize(
    ("size", "stored"),
    [((3000, 2000), (2048, 1365)), ((1200, 3072), (800, 2048)), ((800, 600), (800, 600))],
)
def test_original_is_kept_within_2048px(
    size: tuple[int, int], stored: tuple[int, int], member: Member
):
    photo = _upload(member, [_image(*size)]).json()["photos"][0]
    assert (photo["width"], photo["height"]) == stored
    with Image.open(io.BytesIO(member.client.get(photo["image_url"]).content)) as image:
        assert image.size == stored


@pytest.mark.parametrize("kind", ["PNG", "WEBP"])
def test_other_formats_become_jpeg(kind: str, member: Member):
    output = io.BytesIO()
    Image.new("RGBA", (30, 20), (255, 0, 0, 0)).save(output, kind)
    photo = _upload(member, [output.getvalue()]).json()["photos"][0]
    with Image.open(io.BytesIO(member.client.get(photo["image_url"]).content)) as image:
        assert image.format == "JPEG"
        assert min(image.getpixel((5, 5))) > 240  # 투명한 부분은 흰색


def test_same_upload_is_saved_once(member: Member, db: Session):
    key = uuid7()
    first = _upload(member, [PARK, HOME], key).json()
    assert _upload(member, [PARK, HOME], key).json() == first
    assert _count(db, Photo, member) == 2
    other = _upload(member, [PARK], key)
    assert other.json()["error"]["code"] == "idempotency_key_reused"


def test_taken_on_does_not_change_activity_date(member: Member, work: Callable[..., int]):
    upload = _upload(member, [PARK], taken_on="2026-01-02").json()
    photo = upload["photos"][0]
    assert (photo["taken_on"], photo["taken_source"]) == ("2026-01-02", "user")
    body = {"content": "산책했어", "input_source": "text", "photo_upload_id": upload["id"]}
    member.post(f"/conversations/{member.talk()}/messages", body)
    work()
    assert _feed(member)["items"][0]["activity_date"] == today_kst().isoformat()


# --- 검수와 재시도 ---


class RecordingReviewer(FakePhotoReviewer):
    """받은 사진 수를 적고, 정한 횟수만큼 실패한다."""

    def __init__(self, failures: int = 0, confidence: float = 0.9) -> None:
        super().__init__()
        self.calls: list[int] = []
        self._failures = failures
        self._confidence = confidence

    def review(self, photos: Sequence[PhotoInput]) -> list[PhotoSummary]:
        self.calls.append(len(photos))
        if self._failures:
            self._failures -= 1
            raise AiTimeoutError
        return [
            summary.model_copy(update={"confidence": self._confidence})
            for summary in super().review(photos)
        ]


def test_photos_are_reviewed_two_at_a_time(member: Member, work: Callable[..., int]):
    reviewer = RecordingReviewer()
    _send(member, [PARK] * 5, "산책했어")
    work(replace(fake_ai_services(), photo_reviewer=reviewer))
    assert sorted(reviewer.calls) == [1, 2, 2]


def test_only_failed_pair_is_retried(member: Member, work: Callable[..., int], db: Session):
    reviewer = RecordingReviewer(failures=2)
    upload_id, _ = _send(member, [PARK] * 10, "산책했어")
    work(replace(fake_ai_services(), photo_reviewer=reviewer))
    assert len(reviewer.calls) == 7
    assert _read(member, upload_id)["status"] == "completed"
    assert (_count(db, Activity, member), _count(db, FeedPost, member)) == (1, 1)


def test_review_that_keeps_failing_asks_the_user(
    member: Member, work: Callable[..., int], db: Session
):
    reviewer = RecordingReviewer(failures=99)
    upload_id, _ = _send(member, [PARK] * 2, "산책했어")
    work(replace(fake_ai_services(), photo_reviewer=reviewer))
    assert len(reviewer.calls) == 3
    upload = _read(member, upload_id)
    assert upload["status"] == "awaiting_confirmation"
    assert {photo["review_status"] for photo in upload["photos"]} == {"failed"}
    assert [len(group["photo_ids"]) for group in upload["groups"]] == [2]
    assert _count(db, FeedPost, member) == _count(db, Activity, member) == 0
    saved = _confirm(member, upload_id, [_as_input(upload["groups"][0], activity_type="walk")])
    assert saved.status_code == 201
    assert {p["review_status"] for p in saved.json()["items"][0]["photos"]} == {"passed"}


def test_unsure_photo_needs_confirmation(member: Member, work: Callable[..., int]):
    upload_id, _ = _send(member, [PARK], "산책했어")
    work(replace(fake_ai_services(), photo_reviewer=RecordingReviewer(confidence=0.3)))
    upload = _read(member, upload_id)
    assert upload["status"] == "awaiting_confirmation"
    assert upload["photos"][0]["review_reason"] == "low_confidence"


def test_grouper_failure_or_bad_answer_proposes_one_group(member: Member, work: Callable[..., int]):
    class Down(FakePhotoGrouper):
        def group(self, summaries: Sequence[PhotoSummary], text: str | None) -> PhotoGrouping:
            raise AiUnavailableError

    class Forgets(FakePhotoGrouper):
        def group(self, summaries: Sequence[PhotoSummary], text: str | None) -> PhotoGrouping:
            return super().group(summaries[1:], text)

    for grouper in (Down(), Forgets()):
        upload_id, _ = _send(member, [PARK, HOME], "산책했어")
        work(replace(fake_ai_services(), photo_grouper=grouper))
        upload = _read(member, upload_id)
        assert upload["status"] == "awaiting_confirmation"
        assert [len(group["photo_ids"]) for group in upload["groups"]] == [2]


def test_photos_wait_for_the_message(member: Member, work: Callable[..., int], db: Session):
    upload_id = _upload(member, [PARK]).json()["id"]
    work()
    upload = _read(member, upload_id)
    assert (upload["status"], upload["reviewed_count"]) == ("reviewing", 1)
    body = {"content": "산책했어", "input_source": "text", "photo_upload_id": upload_id}
    talk = member.talk()
    assert member.post(f"/conversations/{talk}/messages", body).status_code == 200
    work()
    assert _read(member, upload_id)["status"] == "completed"
    again = member.post(f"/conversations/{talk}/messages", body)
    assert (again.status_code, again.json()["error"]["code"]) == (409, "invalid_status")


def test_health_records_do_not_wait_for_photos(member: Member, db: Session):
    _send(member, [PARK], "산책했고 기침했어 5.2kg이야")
    assert _count(db, HealthNote, member) == _count(db, WeightMeasurement, member) == 1
    assert _count(db, Activity, member) == 0


def test_job_of_a_dead_server_is_resumed(member: Member, work: Callable[..., int], db: Session):
    upload_id, _ = _send(member, [PARK], "산책했어")
    db.execute(
        update(Job)
        .where(Job.status == "queued")
        .values(status="running", attempts=1, locked_until=func.now() - timedelta(minutes=1))
    )
    db.commit()
    work()
    assert _read(member, upload_id)["status"] == "completed"


# --- 그룹 확인 ---


@pytest.fixture
def mixed(member: Member, work: Callable[..., int]) -> tuple[str, dict[str, Any]]:
    """공원 6장과 집 4장. 5번째 묶음 경계를 넘어 그룹이 나뉜다."""
    upload_id, _ = _send(member, [PARK] * 5 + [HOME] * 4 + [PARK], "공원에서 산책했어")
    work()
    return upload_id, _read(member, upload_id)


def test_mixed_photos_wait_for_confirmation(
    mixed: tuple[str, dict[str, Any]], member: Member, db: Session
):
    _, upload = mixed
    assert upload["status"] == "awaiting_confirmation"
    assert [len(group["photo_ids"]) for group in upload["groups"]] == [6, 4]
    assert [group["activity_type"] for group in upload["groups"]] == ["walk", None]
    assert _count(db, FeedPost, member) == _count(db, Activity, member) == 0
    assert _feed(member)["items"] == []
    stats = member.get(f"/pets/{member.pet_id}/stats", period="week").json()
    assert stats["counts"] is None


def test_two_posts_for_one_walk_count_once(
    mixed: tuple[str, dict[str, Any]], member: Member, db: Session
):
    upload_id, upload = mixed
    day = today_kst().isoformat()
    first, second = upload["groups"]
    moved = first["photo_ids"].pop()
    second["photo_ids"].insert(0, moved)
    walk = {"activity_type": "walk", "activity_key": "a1", "activity_date": day}
    groups = [_as_input(first, **walk, tags=["공원", "공원"]), _as_input(second, **walk)]
    key = uuid7()
    saved = _confirm(member, upload_id, groups, key)
    assert saved.status_code == 201, saved.text
    posts = saved.json()["items"]
    assert [len(post["photos"]) for post in posts] == [5, 5]
    assert [photo["id"] for photo in posts[1]["photos"]][0] == moved
    assert posts[0]["activity"]["id"] == posts[1]["activity"]["id"]
    assert posts[0]["tags"] == ["공원"]

    assert _confirm(member, upload_id, groups, key).json() == saved.json()
    late = _confirm(member, upload_id, groups)
    assert (late.status_code, late.json()["error"]["code"]) == (409, "invalid_status")
    assert (_count(db, FeedPost, member), _count(db, Activity, member)) == (2, 1)
    stats = member.get(f"/pets/{member.pet_id}/stats", period="week").json()
    assert stats["counts"]["walk"] == 1

    batch = db.get_one(UploadBatch, uuid.UUID(upload_id))
    assert (batch.proposal, batch.was_corrected, batch.proposed_group_count) == (None, True, 2)
    analyses = db.scalars(select(Photo.analysis).where(Photo.batch_id == batch.id))
    assert set(analyses) == {None}


def test_unchanged_groups_are_not_corrected(
    mixed: tuple[str, dict[str, Any]], member: Member, db: Session
):
    upload_id, upload = mixed
    assert _confirm(member, upload_id, [_as_input(g) for g in upload["groups"]]).status_code == 201
    batch = db.get_one(UploadBatch, uuid.UUID(upload_id))
    assert batch.was_corrected is False


def test_every_photo_must_be_in_one_group(mixed: tuple[str, dict[str, Any]], member: Member):
    upload_id, upload = mixed
    first, second = (_as_input(group) for group in upload["groups"])
    missing = first | {"photo_ids": first["photo_ids"][1:]}
    stranger = first | {"photo_ids": [*first["photo_ids"], str(uuid7())]}
    conflict = second | {"activity_type": "vet", "activity_key": first["activity_key"]}
    for groups in ([first], [missing, second], [stranger, second], [first, conflict]):
        response = _confirm(member, upload_id, groups)
        assert response.status_code == 400
        assert response.json()["error"]["details"][0]["field"] == "groups"
    assert _read(member, upload_id)["status"] == "awaiting_confirmation"


def test_spoken_date_is_used(member: Member, work: Callable[..., int]):
    _send(member, [PARK], "어제 산책했어")
    work()
    post = _feed(member)["items"][0]
    yesterday = (today_kst() - timedelta(days=1)).isoformat()
    assert (post["activity_date"], post["activity_date_source"]) == (yesterday, "user")
    assert post["activity"]["date"] == yesterday


def test_activity_without_photos_is_kept(member: Member, work: Callable[..., int], db: Session):
    """사진은 산책뿐이어도 글에서 말한 병원 방문을 잃어버리지 않는다."""
    _send(member, [PARK], "산책하고 병원 다녀왔어")
    work()
    db.rollback()
    kinds = db.scalars(select(Activity.activity_type).where(Activity.pet_id == member.pet_id))
    assert sorted(kinds) == ["vet", "walk"]
    assert _count(db, FeedPost, member) == 2


def test_two_confirmations_at_once(mixed: tuple[str, dict[str, Any]], member: Member, db: Session):
    upload_id, upload = mixed
    groups = [_as_input(group) for group in upload["groups"]]
    with ThreadPoolExecutor(3) as pool:
        codes = list(pool.map(lambda _: _confirm(member, upload_id, groups).status_code, range(3)))
    assert sorted(codes) == [201, 409, 409]
    assert (_count(db, FeedPost, member), _count(db, Activity, member)) == (2, 1)


# --- 취소와 정리 ---


def _files(tmp_path: Path) -> int:
    return sum(path.is_file() for path in (tmp_path / "files").rglob("*"))


def test_cancel_removes_files(
    member: Member, work: Callable[..., int], db: Session, tmp_path: Path
):
    upload_id, _ = _send(member, [PARK, HOME])
    assert _files(tmp_path) == 4
    path = f"/pets/{member.pet_id}/photo-uploads/{upload_id}"
    assert member.send("DELETE", path).status_code == 204
    work()
    assert _files(tmp_path) == 0 == _count(db, Photo, member)
    assert _read(member, upload_id)["status"] == "cancelled"
    assert member.send("DELETE", path).status_code == 409
    assert _feed(member)["items"] == []


def test_saved_upload_cannot_be_cancelled(member: Member, work: Callable[..., int]):
    upload_id, _ = _send(member, [PARK])
    work()
    response = member.send("DELETE", f"/pets/{member.pet_id}/photo-uploads/{upload_id}")
    assert response.json()["error"]["code"] == "invalid_status"


def test_unconfirmed_upload_expires(
    mixed: tuple[str, dict[str, Any]],
    member: Member,
    work: Callable[..., int],
    engine: Engine,
    db: Session,
    tmp_path: Path,
):
    upload_id, _ = mixed
    batch = update(UploadBatch).where(UploadBatch.id == uuid.UUID(upload_id))
    db.execute(batch.values(expires_at=func.now() - timedelta(minutes=1)))
    db.commit()
    delete_expired(engine)
    work()
    assert _files(tmp_path) == 0 == _count(db, UploadBatch, member)


# --- 피드 ---


@pytest.fixture
def post(member: Member, work: Callable[..., int]) -> dict[str, Any]:
    _send(member, [PARK], "공원에서 산책했어")
    work()
    return _feed(member)["items"][0]


def _post_path(member: Member, post: dict[str, Any]) -> str:
    return f"/pets/{member.pet_id}/feed-posts/{post['id']}"


def test_feed_is_paged_without_gaps(member: Member):
    talk = member.talk()
    for text in ("산책했어", "어제 미용했어", "병원 다녀왔어", "어제 산책했어", "미용했어"):
        member.say(talk, text)
    seen, cursor = [], None
    for _ in range(3):
        page = _feed(member, limit=2, **({"cursor": cursor} if cursor else {}))
        seen += page["items"]
        cursor = page["next_cursor"]
    assert cursor is None
    assert [item["content"] for item in seen] == [
        "미용했어",
        "병원 다녀왔어",
        "산책했어",
        "어제 산책했어",
        "어제 미용했어",
    ]
    today = today_kst().isoformat()
    assert len(_feed(member, date_from=today)["items"]) == 3
    assert len(_feed(member, date_to=(today_kst() - timedelta(days=1)).isoformat())["items"]) == 2


def test_edit_text_and_tags(post: dict[str, Any], member: Member, db: Session):
    path = _post_path(member, post)
    edited = member.send("PATCH", path, json={"content": "첫눈 오는 날", "tags": ["첫눈"]}).json()
    assert (edited["content"], edited["tags"]) == ("첫눈 오는 날", ["첫눈"])
    assert member.get(path.removeprefix("/api/v1")).json() == edited
    only_tags = member.send("PATCH", path, json={"tags": []}).json()
    assert (only_tags["content"], only_tags["tags"]) == ("첫눈 오는 날", [])
    assert member.send("PATCH", path, json={"content": None}).json()["content"] is None
    assert _count(db, Activity, member) == 1


def test_text_post_cannot_be_empty(member: Member):
    member.say(member.talk(), "산책했어")
    path = _post_path(member, _feed(member)["items"][0])
    for content in (None, " "):
        response = member.send("PATCH", path, json={"content": content})
        assert response.status_code == 400
        assert response.json()["error"]["details"][0]["field"] == "content"


@pytest.mark.parametrize("with_activity", [True, False])
def test_date_change_needs_a_choice(
    with_activity: bool, post: dict[str, Any], member: Member, db: Session
):
    path, day = _post_path(member, post), (today_kst() - timedelta(days=3)).isoformat()
    asked = member.send("PATCH", path, json={"activity_date": day, "content": "바뀌면 안 됨"})
    assert (asked.status_code, asked.json()["error"]["code"]) == (
        409,
        "activity_date_choice_required",
    )
    assert member.get(path).json() == post
    same_day = member.send("PATCH", path, json={"activity_date": post["activity_date"]})
    assert same_day.status_code == 200

    body = {"activity_date": day, "update_linked_activity": with_activity}
    changed = member.send("PATCH", path, json=body).json()
    assert (changed["activity_date"], changed["activity_date_source"]) == (day, "user")
    expected = day if with_activity else post["activity_date"]
    assert changed["activity"]["date"] == expected


def test_delete_needs_a_choice(
    post: dict[str, Any], member: Member, work: Callable[..., int], db: Session, tmp_path: Path
):
    path = _post_path(member, post)
    asked = member.send("DELETE", path)
    assert asked.json()["error"]["code"] == "activity_delete_choice_required"
    assert _count(db, FeedPost, member) == 1
    assert member.send("DELETE", f"{path}?delete_activity=false").status_code == 204
    assert (_count(db, FeedPost, member), _count(db, Activity, member)) == (0, 1)
    assert member.get(path).status_code == 404
    work()
    assert _files(tmp_path) == 0


def test_shared_activity_is_deleted_with_last_post(
    mixed: tuple[str, dict[str, Any]], member: Member, db: Session
):
    upload_id, upload = mixed
    walk = {"activity_type": "walk", "activity_key": "a1"}
    groups = [_as_input(group, **walk) for group in upload["groups"]]
    posts = _confirm(member, upload_id, groups).json()["items"]
    for post, left in zip(posts, (1, 0), strict=True):
        path = f"{_post_path(member, post)}?delete_activity=true"
        assert member.send("DELETE", path).status_code == 204
        assert _count(db, Activity, member) == left


def test_other_member_gets_404(
    mixed: tuple[str, dict[str, Any]], member: Member, new_member: Callable[..., Member]
):
    upload_id, upload = mixed
    other, photo = new_member(), upload["photos"][0]["id"]
    groups = [_as_input(group) for group in upload["groups"]]
    # 남의 반려동물 주소로도, 내 반려동물 주소에 남의 기록 ID를 넣어도 찾을 수 없다.
    for pet_id in (member.pet_id, other.pet_id):
        base = f"/pets/{pet_id}"
        responses = [
            other.get(f"{base}/photo-uploads/{upload_id}"),
            other.send("DELETE", f"{base}/photo-uploads/{upload_id}"),
            other.post(f"{base}/photo-uploads/{upload_id}/confirmation", {"groups": groups}),
            other.get(f"{base}/photos/{photo}/image"),
        ]
        assert [response.status_code for response in responses] == [404] * 4
    assert other.get(f"/pets/{member.pet_id}/feed").status_code == 404
    body = {"content": "산책", "input_source": "text", "photo_upload_id": upload_id}
    assert other.post(f"/conversations/{other.talk()}/messages", body).status_code == 404
    member.client.cookies.clear()
    assert member.get(f"/pets/{member.pet_id}/photos/{photo}/image").status_code == 401


def test_storage_key_cannot_leave_the_folder(storage: LocalStorage):
    for key in ("../secret", "/etc/passwd", "a/../../b", ""):
        with pytest.raises(ValueError):
            storage.read(key)


def test_message_shows_photos_in_the_order_they_were_sent(member: Member):
    upload_id, talk = _send(member, [PARK] * 10, "산책했어")
    sent = [photo["id"] for photo in _read(member, upload_id)["photos"]]
    message = member.get(f"/conversations/{talk}/messages").json()["items"][1]
    assert message["photo_ids"] == sent


# --- 사진 1장, 월별 개수, 활동 연결 ---


@pytest.fixture
def trio(member: Member, work: Callable[..., int]) -> dict[str, Any]:
    """사진 3장과 글이 있는 게시물"""
    _send(member, [PARK] * 3, "공원에서 산책했어")
    work()
    return _feed(member)["items"][0]


def _photo_path(member: Member, photo: dict[str, Any]) -> str:
    return f"/pets/{member.pet_id}/photos/{photo['id']}"


def test_examples_match_schemas():
    for model, value in (
        (schemas.Photo, examples.PHOTO),
        (schemas.Photo, examples.UPDATED_PHOTO),
        (schemas.FeedMonth, examples.FEED_MONTHS["items"][0]),
    ):
        assert model.model_validate(value).model_dump(mode="json") == value


def test_photo_list_is_paged_without_unconfirmed(trio: dict[str, Any], member: Member):
    path = f"/pets/{member.pet_id}/photos"
    waiting = _upload(member, [PARK]).json()["photos"][0]
    first = member.get(path, limit=2).json()
    rest = member.get(path, limit=2, cursor=first["next_cursor"]).json()
    assert rest["next_cursor"] is None
    assert first["items"] + rest["items"] == trio["photos"][::-1]
    assert member.get(_photo_path(member, trio["photos"][0])).json() == trio["photos"][0]
    assert member.get(path, cursor=trio["id"]).status_code == 400
    # 확인 전 사진은 볼 수만 있고, 지우려면 업로드를 취소한다.
    assert member.get(_photo_path(member, waiting)).json()["post_id"] is None
    assert member.send("DELETE", _photo_path(member, waiting)).status_code == 404


def test_edit_photo_keeps_activity_date(trio: dict[str, Any], member: Member):
    before = trio["photos"][1]
    path = _photo_path(member, before)
    edited = member.send("PATCH", path, json={"taken_on": "2026-01-02"}).json()
    assert edited == before | {"taken_on": "2026-01-02", "taken_source": "user"}
    commented = member.send("PATCH", path, json={"comment": " 첫눈 "}).json()
    assert commented == edited | {"comment": "첫눈"}
    post = member.get(_post_path(member, trio)).json()
    assert post == trio | {"photos": [trio["photos"][0], commented, trio["photos"][2]]}
    cleared = member.send("PATCH", path, json={"taken_on": None, "comment": None}).json()
    assert cleared == before
    future = (today_kst() + timedelta(days=1)).isoformat()
    for wrong in ({"taken_on": future}, {"comment": "가" * 201}):
        assert member.send("PATCH", path, json=wrong).status_code == 400


def test_delete_photos_one_by_one(
    trio: dict[str, Any], member: Member, work: Callable[..., int], db: Session, tmp_path: Path
):
    first, second, third = trio["photos"]
    assert member.send("DELETE", _photo_path(member, first)).status_code == 204
    assert member.get(_photo_path(member, first)).status_code == 404
    left = member.get(_post_path(member, trio)).json()
    assert left["photos"] == [second | {"position": 1}, third | {"position": 2}]
    work()
    assert _files(tmp_path) == 4  # 남은 사진 2장의 원본과 썸네일
    for photo in (second, third):
        assert member.send("DELETE", _photo_path(member, photo)).status_code == 204
    # 글이 있으면 글 게시물로 남고 활동도 그대로이다.
    assert member.get(_post_path(member, trio)).json() == trio | {"photos": []}
    assert _count(db, Activity, member) == 1


def test_last_photo_without_text_deletes_post(trio: dict[str, Any], member: Member, db: Session):
    member.send("PATCH", _post_path(member, trio), json={"content": None})
    with ThreadPoolExecutor(3) as pool:  # 동시에 지워도 빈 게시물이 남지 않는다.
        results = pool.map(
            lambda photo: member.send("DELETE", _photo_path(member, photo)).status_code,
            trio["photos"],
        )
    assert list(results) == [204] * 3
    assert (_count(db, FeedPost, member), _count(db, Activity, member)) == (0, 1)


def test_months_count_posts_and_photos(trio: dict[str, Any], member: Member):
    path = f"/pets/{member.pet_id}/feed/months"
    this_month = trio["activity_date"][:7]
    member.say(member.talk(), "미용했어")
    assert member.get(path).json() == {
        "items": [{"month": this_month, "post_count": 2, "photo_count": 3}],
        "next_cursor": None,
    }
    body = {"activity_date": "2025-01-31", "update_linked_activity": False}
    member.send("PATCH", _post_path(member, trio), json=body)
    assert member.get(path).json()["items"] == [
        {"month": this_month, "post_count": 1, "photo_count": 0},
        {"month": "2025-01", "post_count": 1, "photo_count": 3},
    ]


def test_link_and_unlink_activity(
    trio: dict[str, Any], member: Member, new_member: Callable[..., Member], db: Session
):
    path = f"{_post_path(member, trio)}/activity"
    member.say(member.talk(), "어제 미용했어")
    grooming = _feed(member)["items"][1]["activity"]
    linked = member.send("PUT", path, json={"activity_id": grooming["id"]}).json()
    assert linked == trio | {"activity": grooming}  # 게시물의 활동일은 그대로이다.
    for _ in range(2):
        assert member.send("DELETE", path).status_code == 204
    assert member.get(_post_path(member, trio)).json() == trio | {"activity": None}
    assert _count(db, Activity, member) == 2

    other = new_member()
    other.say(other.talk(), "산책했어")
    foreign = _feed(other)["items"][0]["activity"]["id"]
    assert member.send("PUT", path, json={"activity_id": foreign}).status_code == 404
    assert member.send("PUT", path, json={}).status_code == 400


def _taken_at(value: Any) -> bytes:
    exif = Image.Exif()
    exif.get_ifd(0x8769)[0x9003] = value
    return _image(exif=exif)


def test_taken_date_is_read_from_photo(member: Member, work: Callable[..., int]):
    future = f"{today_kst() + timedelta(days=2):%Y:%m:%d} 10:00:00"
    files = [_taken_at("2026:01:02 23:59:59"), _taken_at("0000:00:00 00:00:00")]
    files += [_taken_at(future), PARK]
    taken = [
        (photo["taken_on"], photo["taken_source"])
        for photo in _upload(member, files).json()["photos"]
    ]
    assert taken == [("2026-01-02", "exif")] + [(None, None)] * 3
    chosen = _upload(member, files[:1], taken_on="2026-02-03").json()["photos"][0]
    assert (chosen["taken_on"], chosen["taken_source"]) == ("2026-02-03", "user")

    _send(member, files[:1], "산책했어")
    work()
    post = _feed(member)["items"][0]
    assert (post["photos"][0]["taken_on"], post["activity_date"]) == (
        "2026-01-02",
        today_kst().isoformat(),
    )


def test_other_member_cannot_touch_photo(
    trio: dict[str, Any], member: Member, new_member: Callable[..., Member]
):
    other, photo = new_member(), trio["photos"][0]["id"]
    for pet_id in (member.pet_id, other.pet_id):
        for method in ("GET", "PATCH", "DELETE"):
            path = f"/pets/{pet_id}/photos/{photo}"
            assert other.send(method, path, json={}).status_code == 404
        link = f"/pets/{pet_id}/feed-posts/{trio['id']}/activity"
        body = {"activity_id": trio["activity"]["id"]}
        assert other.send("PUT", link, json=body).status_code == 404
        assert other.send("DELETE", link).status_code == 404
    for path in ("photos", "feed/months"):
        assert other.get(f"/pets/{member.pet_id}/{path}").status_code == 404
    assert (
        member.client.delete(f"/api/v1{_photo_path(member, trio['photos'][0])}").status_code == 403
    )
    assert member.get(_post_path(member, trio)).json() == trio
