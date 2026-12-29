"""홈 요약 테스트 (API-019)."""

import uuid
from collections.abc import Callable
from datetime import date, time, timedelta
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.clock import today_kst
from app.health.models import HealthNote
from app.home.examples import HOME
from app.home.schemas import Home
from app.pets.models import Pet
from app.schedules.models import Schedule, ScheduleOccurrence
from tests.conftest import Member


def _home(member: Member) -> dict[str, Any]:
    response = member.get(f"/pets/{member.pet_id}/home")
    assert response.status_code == 200, response.text
    return response.json()


def _owner(db: Session, member: Member) -> dict[str, uuid.UUID]:
    pet = db.scalars(select(Pet).where(Pet.id == uuid.UUID(member.pet_id))).one()
    return {"pet_id": pet.id, "user_id": pet.user_id}


def _plan(
    db: Session, member: Member, title: str, *days: date, status: str = "planned", **values: Any
) -> None:
    """챗봇 등록을 거치지 않고 DB에 바로 넣는다."""
    schedule = Schedule(
        **_owner(db, member),
        title=title,
        schedule_type="medication",
        starts_on=days[0],
        generated_until=days[-1],
        rrule="FREQ=MONTHLY" if len(days) > 1 else None,
    )
    db.add(schedule)
    db.flush()
    db.add_all(
        ScheduleOccurrence(
            schedule_id=schedule.id, original_date=day, occurs_on=day, status=status, **values
        )
        for day in days
    )
    db.commit()


def test_example_matches_schema():
    assert Home.model_validate(HOME).model_dump(mode="json") == HOME


def test_empty_home(member: Member):
    assert _home(member) == {
        "recent_posts": [],
        "recent_activities": [],
        "recent_health_notes": [],
        "recent_medical_visits": [],
        "upcoming_occurrences": [],
    }


def test_recent_records_match_their_own_apis(member: Member):
    for _ in range(5):
        member.say(member.talk(), "산책했어")
    for days in range(3):
        body = {
            "visited_on": (today_kst() - timedelta(days=days)).isoformat(),
            "visit_type": "consultation",
            "summary": f"{days}일 전 진료",
            "document_type": "other",
            "visit_choice": "new_visit",
        }
        assert member.post(f"/pets/{member.pet_id}/medical-visits", body).status_code == 201
    home = _home(member)
    for name, path, count in (
        ("recent_posts", "feed", 4),
        ("recent_activities", "activities", 4),
        ("recent_medical_visits", "medical-visits", 2),
    ):
        items = member.get(f"/pets/{member.pet_id}/{path}").json()["items"]
        assert len(items) > count
        assert home[name] == items[:count]


def test_latest_note_of_each_type(member: Member, db: Session):
    today = today_kst()
    notes = [
        ("medication", 40, "지지난달 심장사상충 약"),
        ("medication", 31, "심장사상충 약"),
        *(("symptom", days, f"기침 {days}일 전") for days in range(5, 0, -1)),
    ]
    db.add_all(
        HealthNote(
            **_owner(db, member),
            note_type=kind,
            noted_on=today - timedelta(days=days),
            content=text,
        )
        for kind, days, text in notes
    )
    db.commit()
    shown = [
        (note["note_type"], note["noted_on"], note["content"])
        for note in _home(member)["recent_health_notes"]
    ]
    assert shown == [
        ("symptom", (today - timedelta(days=1)).isoformat(), "기침 1일 전"),
        ("medication", (today - timedelta(days=31)).isoformat(), "심장사상충 약"),
    ]


def test_upcoming_plans(member: Member, db: Session):
    today = today_kst()
    after = [today + timedelta(days=days) for days in range(40)]
    _plan(db, member, "지난 일정", today - timedelta(days=1))
    _plan(db, member, "끝난 일정", today, status="done")
    _plan(db, member, "저녁 약", today, start_time=time(20, 0))
    _plan(db, member, "시각 없는 일정", today)
    _plan(db, member, "매달 약", after[3], after[33], title_override="이번만 바꾼 이름")
    plans = _home(member)["upcoming_occurrences"]
    assert [(plan["title"], plan["occurs_on"], plan["start_time"]) for plan in plans] == [
        ("시각 없는 일정", today.isoformat(), None),
        ("저녁 약", today.isoformat(), "20:00"),
        ("이번만 바꾼 이름", after[3].isoformat(), None),
    ]
    assert [plan["is_recurring"] for plan in plans] == [False, False, True]
    assert plans[2]["recurrence_text"].startswith("매월")


def test_only_own_records(
    new_member: Callable[..., Member], browser: Callable[[], TestClient], db: Session
):
    owner, other = new_member(), new_member()
    owner.say(owner.talk(), "산책했어")
    owner.say(owner.talk(), "기침했어")
    _plan(db, owner, "약", today_kst())
    assert all(records == [] for records in _home(other).values())
    path = f"/pets/{owner.pet_id}/home"
    assert other.get(path).status_code == 404
    assert browser().get(f"/api/v1{path}").status_code == 401
