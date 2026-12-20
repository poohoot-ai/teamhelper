"""몸무게·건강 메모 조회와 활동 통계 테스트."""

import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from app.activities.models import Activity
from app.health.models import HealthNote, WeightMeasurement
from app.stats import service
from tests.conftest import Member

TODAY = date(2026, 12, 16)  # 수요일


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(service, "today_kst", lambda: TODAY)


def _owner(member: Member) -> dict[str, uuid.UUID]:
    return {
        "user_id": uuid.UUID(member.get("/me").json()["id"]),
        "pet_id": uuid.UUID(member.pet_id),
    }


def _add(db: Session, member: Member, *records: tuple[str, date]) -> None:
    owner = _owner(member)
    db.add_all(
        Activity(
            **owner,
            activity_type=kind,
            title=kind,
            raw_text=kind,
            occurred_on=day,
            date_source="user",
            posted_at=datetime.now(UTC),
            input_source="text",
        )
        for kind, day in records
    )
    db.commit()


def _stats(member: Member, **params: str) -> dict:
    response = member.get(f"/pets/{member.pet_id}/stats", **params)
    assert response.status_code == 200, response.text
    return response.json()


def test_weekly_stats(member: Member, db: Session):
    _add(
        db,
        member,
        ("walk", date(2026, 12, 14)),
        ("walk", date(2026, 12, 14)),
        ("vet", TODAY),
        ("walk", date(2026, 12, 13)),
        ("other", date(2026, 12, 1)),
    )
    stats = _stats(member, period="week")
    assert (stats["start_date"], stats["end_date"]) == ("2026-12-14", "2026-12-20")
    assert stats["counts"] == {"walk": 2, "vet": 1, "grooming": 0}
    assert stats["days_without_records"] == 1
    assert stats["walk_trend"] == [
        {"week_start": "2026-11-16", "count": None},
        {"week_start": "2026-11-23", "count": None},
        {"week_start": "2026-11-30", "count": 0},
        {"week_start": "2026-12-07", "count": 1},
        {"week_start": "2026-12-14", "count": 2},
    ]


def test_monthly_stats(member: Member, db: Session):
    _add(db, member, ("grooming", date(2026, 12, 1)), ("walk", date(2026, 11, 30)))
    december = _stats(member, period="month")
    assert (december["start_date"], december["end_date"]) == ("2026-12-01", "2026-12-31")
    assert december["counts"] == {"walk": 0, "vet": 0, "grooming": 1}
    assert december["days_without_records"] == 15
    november = _stats(member, period="month", date="2026-11-10")
    assert november["counts"]["walk"] == 1
    assert november["days_without_records"] == 29
    assert november["walk_trend"][-1] == {"week_start": "2026-11-30", "count": 1}


def test_no_record_is_not_zero(member: Member, db: Session):
    empty = _stats(member, period="week")
    assert (empty["has_records"], empty["counts"]) == (False, None)
    _add(db, member, ("other", TODAY))
    only_other = _stats(member, period="week")
    assert (only_other["has_records"], only_other["counts"]["walk"]) == (True, 0)


def test_stats_need_period(member: Member):
    response = member.get(f"/pets/{member.pet_id}/stats")
    assert response.status_code == 400


def test_weights_are_in_date_order(member: Member, db: Session):
    owner = _owner(member)
    for day, weight in ((3, 5), (1, 4), (2, 4.5)):
        db.add(
            WeightMeasurement(
                **owner, measured_on=date(2026, 12, day), weight_kg=weight, source="chat"
            )
        )
    db.commit()
    path = f"/pets/{member.pet_id}/weights"
    assert [item["weight_kg"] for item in member.get(path).json()["items"]] == [4, 4.5, 5]
    ranged = member.get(path, date_from="2026-12-02", date_to="2026-12-02").json()
    assert [item["weight_kg"] for item in ranged["items"]] == [4.5]


def test_notes_are_paged(member: Member, db: Session):
    owner = _owner(member)
    for index in range(5):
        day = TODAY - timedelta(days=index // 2)
        db.add(HealthNote(**owner, noted_on=day, note_type="symptom", content=str(index)))
    db.commit()
    path, seen, cursor = f"/pets/{member.pet_id}/health-notes", [], None
    for _ in range(3):
        page = member.get(path, limit=2, **({"cursor": cursor} if cursor else {})).json()
        seen += page["items"]
        cursor = page["next_cursor"]
    assert cursor is None
    assert len({item["id"] for item in seen}) == 5
    assert [item["noted_on"] for item in seen] == sorted(
        (item["noted_on"] for item in seen), reverse=True
    )
