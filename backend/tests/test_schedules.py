"""반복 규칙 계산과 일정·회차 API 테스트 (API-070~074, 089)."""

import uuid
from collections.abc import Callable
from datetime import UTC, date, datetime, time, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.clock import KST, today_kst
from app.pets.models import Pet
from app.schedules import examples, schemas, service
from app.schedules.models import Schedule, ScheduleOccurrence
from app.schedules.recurrence import dates_between, describe, format_rule, parse_rule
from tests.conftest import Member


def _dates(rule: str, start: date, last: date) -> list[str]:
    return [day.isoformat() for day in dates_between(start, parse_rule(rule), start, last)]


def test_month_end_returns_to_original_day():
    found = _dates("FREQ=MONTHLY", date(2027, 1, 31), date(2027, 5, 31))
    assert found == ["2027-01-31", "2027-02-28", "2027-03-31", "2027-04-30", "2027-05-31"]
    leap = _dates("FREQ=MONTHLY;BYMONTHDAY=29", date(2028, 1, 29), date(2028, 3, 31))
    assert leap == ["2028-01-29", "2028-02-29", "2028-03-29"]
    yearly = _dates("FREQ=YEARLY", date(2028, 2, 29), date(2032, 12, 31))
    assert yearly == ["2028-02-29", "2029-02-28", "2030-02-28", "2031-02-28", "2032-02-29"]


def test_weekly_and_daily():
    found = _dates("FREQ=WEEKLY;INTERVAL=2;BYDAY=TU,FR", date(2026, 12, 23), date(2027, 1, 10))
    assert found == ["2026-12-25", "2027-01-05", "2027-01-08"]
    assert len(_dates("FREQ=DAILY;INTERVAL=3", date(2026, 12, 1), date(2026, 12, 10))) == 4


@pytest.mark.parametrize(
    ("rule", "text"),
    [
        ("FREQ=DAILY", "매일"),
        ("RRULE:FREQ=WEEKLY", "매주 화요일"),
        ("FREQ=WEEKLY;INTERVAL=2;BYDAY=FR,MO", "2주마다 월·금요일"),
        ("FREQ=MONTHLY", "매월 29일 (없으면 말일)"),
        ("FREQ=MONTHLY;BYMONTHDAY=10;INTERVAL=3", "3개월마다 10일"),
        ("FREQ=YEARLY", "매년 12월 29일"),
    ],
)
def test_describe(rule: str, text: str):
    parsed = parse_rule(rule)
    assert describe(parsed, date(2026, 12, 29)) == text
    assert parse_rule(format_rule(parsed)) == parsed


@pytest.mark.parametrize(
    "rule",
    ["", "FREQ=HOURLY", "FREQ=DAILY;COUNT=3", "FREQ=WEEKLY;BYDAY=XX", "FREQ=DAILY;INTERVAL=0"],
)
def test_unsupported_rules(rule: str):
    with pytest.raises(ValueError):
        parse_rule(rule)


# --- API ---

Make = Callable[..., Schedule]


@pytest.fixture
def make(member: Member, db: Session) -> Make:
    def create(
        title: str = "병원 재진", kind: str = "vet", days: int = 3, **values: Any
    ) -> Schedule:
        pet = db.get_one(Pet, uuid.UUID(member.pet_id))
        options: dict[str, Any] = {"start_time": None, "rrule": None, "ends_on": None} | values
        schedule = service.create_schedule(
            db,
            pet,
            created_by=pet.user_id,
            title=title,
            schedule_type=kind,
            starts_on=today_kst() + timedelta(days=days),
            source_message_id=None,
            now=datetime.now(UTC),
            **options,
        )
        db.commit()
        return schedule

    return create


def _occurrences(member: Member, day: date) -> list[dict[str, Any]]:
    calendar = member.get(f"/pets/{member.pet_id}/calendar", month=f"{day:%Y-%m}").json()
    return [
        row
        for found in calendar["days"]
        if found["date"] == day.isoformat()
        for row in found["occurrences"]
    ]


def test_calendar_shows_activities_and_occurrences(member: Member, make: Make):
    member.say(member.talk(), "산책했어")
    schedule = make(days=0, start_time=time(14, 0))
    today = today_kst()
    calendar = member.get(f"/pets/{member.pet_id}/calendar", month=f"{today:%Y-%m}").json()
    [day] = calendar["days"]
    assert (calendar["month"], day["date"]) == (f"{today:%Y-%m}", today.isoformat())
    assert day["activities"][0]["activity_type"] == "walk"
    row = day["occurrences"][0]
    assert (row["schedule_id"], row["start_time"]) == (str(schedule.id), "14:00")
    assert (row["is_recurring"], row["status"]) == (False, "planned")
    for wrong in ("2026-13", "2026-1", "abc"):
        assert member.get(f"/pets/{member.pet_id}/calendar", month=wrong).status_code == 400


def test_remind_time(member: Member, make: Make):
    make(days=1)
    make(days=1, kind="walk", title="산책")
    day = today_kst() + timedelta(days=1)
    by_kind = {row["schedule_type"]: row["remind_at"] for row in _occurrences(member, day)}
    assert by_kind["walk"] is None
    assert datetime.fromisoformat(by_kind["vet"]) == datetime.combine(day, time(6), KST)
    now = datetime.combine(day, time(6), KST)
    assert service.remind_at_for("vet", day, now) is None


def test_done_does_not_make_activity(member: Member, make: Make, new_member: Callable[..., Member]):
    make(days=0)
    row = _occurrences(member, today_kst())[0]
    path = f"/pets/{member.pet_id}/occurrences/{row['id']}"
    done = member.send("PATCH", path, json={"status": "done"}).json()
    assert (done["status"], done["activity"]) == ("done", None)
    assert member.get(f"/pets/{member.pet_id}/activities").json()["items"] == []

    member.say(member.talk(), "병원 다녀왔어")
    activity = member.get(f"/pets/{member.pet_id}/activities").json()["items"][0]
    linked = member.send("PATCH", path, json={"activity_id": activity["id"]}).json()
    assert linked["activity"]["id"] == activity["id"]
    back = member.send("PATCH", path, json={"status": "planned"}).json()
    assert back["activity"] is None
    refused = member.send("PATCH", path, json={"activity_id": activity["id"]})
    assert refused.json()["error"]["code"] == "invalid_status"

    other = new_member()
    other.say(other.talk(), "병원 다녀왔어")
    foreign = other.get(f"/pets/{other.pet_id}/activities").json()["items"][0]["id"]
    body = {"status": "done", "activity_id": foreign}
    assert member.send("PATCH", path, json=body).status_code == 404
    assert other.send("PATCH", path, json={"status": "done"}).status_code == 404


def test_edit_one_occurrence(member: Member, make: Make):
    schedule = make(title="심장사상충 약", kind="medication", rrule="FREQ=DAILY")
    day = schedule.starts_on
    row = _occurrences(member, day)[0]
    path = f"/pets/{member.pet_id}/occurrences/{row['id']}"
    moved = (day + timedelta(days=1)).isoformat()
    body = {"title": "약 (병원에서)", "occurs_on": moved, "start_time": "09:00"}
    changed = member.send("PATCH", path, json=body).json()
    assert (changed["title"], changed["occurs_on"]) == ("약 (병원에서)", moved)
    titles = sorted(row["title"] for row in _occurrences(member, day + timedelta(days=1)))
    assert titles == ["심장사상충 약", "약 (병원에서)"]
    assert member.send("DELETE", path).status_code == 204
    assert member.send("DELETE", path).status_code == 404
    listed = member.get(f"/pets/{member.pet_id}/schedules").json()["items"]
    assert listed[0]["next_occurs_on"] == moved  # 반복 일정은 남는다.


def test_deleting_single_occurrence_deletes_schedule(member: Member, make: Make):
    schedule = make()
    row = _occurrences(member, schedule.starts_on)[0]
    member.send("DELETE", f"/pets/{member.pet_id}/occurrences/{row['id']}")
    assert member.get(f"/pets/{member.pet_id}/schedules").json()["items"] == []


def test_schedule_list_order(member: Member, make: Make):
    make(title="끝난 일정", days=-5)
    make(title="나중", days=9)
    make(title="매월", days=2, rrule="FREQ=MONTHLY")
    path = f"/pets/{member.pet_id}/schedules"
    first = member.get(path, limit=2).json()
    second = member.get(path, limit=2, cursor=first["next_cursor"]).json()
    items = first["items"] + second["items"]
    assert [row["title"] for row in items] == ["매월", "나중", "끝난 일정"]
    assert items[2]["next_occurs_on"] is None
    assert [row["title"] for row in member.get(path, kind="recurring").json()["items"]] == ["매월"]
    assert len(member.get(path, kind="single").json()["items"]) == 2


def _rows(db: Session, schedule: Schedule) -> list[ScheduleOccurrence]:
    db.expire_all()
    return list(
        db.scalars(
            select(ScheduleOccurrence)
            .where(ScheduleOccurrence.schedule_id == schedule.id)
            .order_by(ScheduleOccurrence.occurs_on)
        )
    )


def test_series_edit_changes_only_later_planned(member: Member, make: Make, db: Session):
    schedule = make(title="약", kind="medication", days=-3, rrule="FREQ=DAILY")
    today = today_kst()
    apply_from = today + timedelta(days=2)
    path = f"/pets/{member.pet_id}/schedules/{schedule.id}"
    body = {"title": "새 약", "start_time": "08:00", "apply_from": apply_from.isoformat()}
    assert member.send("PATCH", path, json=body).json()["title"] == "새 약"
    for row in _rows(db, schedule):
        later = row.occurs_on >= apply_from
        assert (row.title_override, row.start_time) == ((None, time(8)) if later else ("약", None))

    weekly = member.send("PATCH", path, json={"rrule": "FREQ=WEEKLY"}).json()
    assert weekly["recurrence_text"].startswith("매주")
    rows = _rows(db, schedule)
    assert [row.occurs_on for row in rows if row.occurs_on < today] == [
        today - timedelta(days=count) for count in (3, 2, 1)
    ]
    later = [row.occurs_on for row in rows if row.occurs_on >= today]
    assert later[0] == schedule.starts_on + timedelta(days=7)
    assert later[1] - later[0] == timedelta(days=7)

    past = (today - timedelta(days=1)).isoformat()
    assert member.send("PATCH", path, json={"apply_from": past}).status_code == 400
    assert member.send("PATCH", path, json={"rrule": "FREQ=HOURLY"}).status_code == 400


def test_end_and_reopen_series(member: Member, make: Make, db: Session):
    schedule = make(rrule="FREQ=DAILY", days=0)
    before = len(_rows(db, schedule))
    path = f"/pets/{member.pet_id}/schedules/{schedule.id}"
    end = today_kst() + timedelta(days=4)
    member.send("PATCH", path, json={"ends_on": end.isoformat()})
    assert len(_rows(db, schedule)) == 5
    member.send("PATCH", path, json={"ends_on": None})
    assert len(_rows(db, schedule)) == before
    early = (today_kst() - timedelta(days=1)).isoformat()
    assert member.send("PATCH", path, json={"ends_on": early}).status_code == 400
    single = make()
    only = f"/pets/{member.pet_id}/schedules/{single.id}"
    assert member.send("PATCH", only, json={"ends_on": end.isoformat()}).status_code == 400
    assert member.send("DELETE", path).status_code == 204
    remaining = member.get(f"/pets/{member.pet_id}/schedules").json()["items"]
    assert [row["id"] for row in remaining] == [str(single.id)]


def test_worker_adds_later_occurrences(make: Make, db: Session):
    schedule = make(rrule="FREQ=MONTHLY", days=0)
    before = _rows(db, schedule)
    service.extend_recurring(db, datetime.now(UTC))
    assert len(_rows(db, schedule)) == len(before)
    service.extend_recurring(db, datetime.now(UTC) + timedelta(days=100))
    assert len(_rows(db, schedule)) >= len(before) + 3


def test_examples_match_schemas():
    for model, value in (
        (schemas.Occurrence, examples.OCCURRENCE),
        (schemas.Occurrence, examples.UPDATED_OCCURRENCE),
        (schemas.Schedule, examples.SCHEDULE),
        (schemas.Calendar, examples.CALENDAR),
    ):
        assert model.model_validate(value).model_dump(mode="json") == value


def test_editing_single_occurrence_updates_schedule(member: Member, make: Make):
    schedule = make(title="병원")
    row = _occurrences(member, schedule.starts_on)[0]
    moved = (schedule.starts_on + timedelta(days=2)).isoformat()
    body = {"title": "병원 재진", "occurs_on": moved, "start_time": "15:30"}
    path = f"/pets/{member.pet_id}/occurrences/{row['id']}"
    assert member.send("PATCH", path, json=body).status_code == 200
    [listed] = member.get(f"/pets/{member.pet_id}/schedules").json()["items"]
    assert (listed["title"], listed["starts_on"], listed["start_time"]) == tuple(body.values())
    assert listed["next_occurs_on"] == moved


def test_type_change_updates_every_planned_reminder(member: Member, make: Make, db: Session):
    schedule = make(days=1, rrule="FREQ=DAILY")
    later = (today_kst() + timedelta(days=5)).isoformat()
    path = f"/pets/{member.pet_id}/schedules/{schedule.id}"
    member.send("PATCH", path, json={"schedule_type": "walk", "apply_from": later})
    assert {row.remind_at for row in _rows(db, schedule)} == {None}


def test_new_rule_with_early_end_leaves_nothing_after_end(member: Member, make: Make, db: Session):
    schedule = make(days=0, rrule="FREQ=DAILY")
    today = today_kst()
    end = today + timedelta(days=2)
    body = {
        "rrule": "FREQ=DAILY;INTERVAL=2",
        "ends_on": end.isoformat(),
        "apply_from": (today + timedelta(days=5)).isoformat(),
    }
    path = f"/pets/{member.pet_id}/schedules/{schedule.id}"
    assert member.send("PATCH", path, json=body).status_code == 200
    assert [row.occurs_on for row in _rows(db, schedule)] == [
        today + timedelta(days=count) for count in range(3)
    ]


def test_rule_change_keeps_done_and_skipped(member: Member, make: Make, db: Session):
    schedule = make(days=0, rrule="FREQ=DAILY")
    today = today_kst()
    for days, status in ((0, "done"), (1, "skipped")):
        row = _occurrences(member, today + timedelta(days=days))[0]
        path = f"/pets/{member.pet_id}/occurrences/{row['id']}"
        assert member.send("PATCH", path, json={"status": status}).status_code == 200
    path = f"/pets/{member.pet_id}/schedules/{schedule.id}"
    member.send("PATCH", path, json={"rrule": "FREQ=DAILY;INTERVAL=2"})
    rows = [(row.occurs_on - today, row.status) for row in _rows(db, schedule)][:4]
    assert [(gap.days, status) for gap, status in rows] == [
        (0, "done"),
        (1, "skipped"),
        (2, "planned"),
        (4, "planned"),
    ]


def test_deleting_linked_activity_keeps_done(member: Member, make: Make):
    make(days=0)
    member.say(member.talk(), "병원 다녀왔어")
    activity = member.get(f"/pets/{member.pet_id}/activities").json()["items"][0]
    row = _occurrences(member, today_kst())[0]
    body = {"status": "done", "activity_id": activity["id"]}
    path = f"/pets/{member.pet_id}/occurrences/{row['id']}"
    assert member.send("PATCH", path, json=body).json()["activity"]["id"] == activity["id"]
    member.send("DELETE", f"/pets/{member.pet_id}/activities/{activity['id']}")
    left = _occurrences(member, today_kst())[0]
    assert (left["status"], left["activity"]) == ("done", None)


def test_only_owner_can_use(
    new_member: Callable[..., Member], make: Make, member: Member, browser: Callable[[], TestClient]
):
    schedule, other = make(), new_member()
    row = _occurrences(member, schedule.starts_on)[0]
    for pet_id in (member.pet_id, other.pet_id):
        for path in (f"occurrences/{row['id']}", f"schedules/{schedule.id}"):
            for method in ("PATCH", "DELETE"):
                assert other.send(method, f"/pets/{pet_id}/{path}", json={}).status_code == 404
    month = f"{schedule.starts_on:%Y-%m}"
    assert other.get(f"/pets/{member.pet_id}/calendar", month=month).status_code == 404
    assert other.get(f"/pets/{member.pet_id}/schedules").status_code == 404
    path = f"/api/v1/pets/{member.pet_id}/schedules/{schedule.id}"
    assert browser().delete(path).status_code == 401
    assert member.client.delete(path).status_code == 403
    assert _occurrences(member, schedule.starts_on) == [row]
