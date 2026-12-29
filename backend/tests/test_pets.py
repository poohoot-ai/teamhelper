"""반려동물 등록, 수정과 나이 계산 테스트."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import delete, update
from sqlalchemy.orm import Session

from app.core.clock import today_kst
from app.core.ids import uuid7
from app.pets.age import display_age, full_months
from app.pets.models import Pet
from tests.conftest import PET, Member


def test_register_once(new_member: Callable[..., Member], db: Session):
    member = new_member(with_pet=False)
    assert member.get("/pets").json() == {"items": [], "next_cursor": None}
    key = uuid7()
    first = member.post("/pets", PET, key)
    assert first.status_code == 201
    pet = first.json()
    assert pet["display_age"] == "약 3살"
    assert pet["age_reference_date"] == today_kst().isoformat()
    assert member.post("/pets", PET, key).json() == pet
    assert member.get("/pets").json()["items"] == [pet]
    assert member.get("/me").json()["pet_id"] == pet["id"]

    again = member.post("/pets", PET)
    assert (again.status_code, again.json()["error"]["code"]) == (409, "pet_already_registered")
    db.execute(delete(Pet).where(Pet.id == pet["id"]))
    db.commit()
    assert member.post("/pets", PET).status_code == 409


def test_two_requests_at_once_register_one_pet(new_member: Callable[..., Member]):
    member = new_member(with_pet=False)
    with ThreadPoolExecutor(4) as pool:
        codes = list(pool.map(lambda _: member.post("/pets", PET).status_code, range(4)))
    assert sorted(codes) == [201, 409, 409, 409]


def test_birth_date_must_match_age(new_member: Callable[..., Member]):
    member = new_member(with_pet=False)
    birth = (today_kst() - timedelta(days=365 * 6)).isoformat()
    wrong = member.post("/pets", PET | {"birth_date": birth})
    assert (wrong.status_code, wrong.json()["error"]["code"]) == (400, "age_birth_mismatch")
    assert "5살" in wrong.json()["error"]["message"]
    right = member.post("/pets", PET | {"birth_date": birth, "age_value": 5})
    assert right.json()["display_age"] == "5살"


@pytest.mark.parametrize(
    "bad",
    [{"name": " "}, {"name": "가" * 21}, {"species": "bird"}, {"birth_date": "2999-01-01"}],
)
def test_bad_pet_is_400(bad: dict, new_member: Callable[..., Member]):
    response = new_member(with_pet=False).post("/pets", PET | bad)
    assert response.status_code == 400
    assert response.json()["error"]["details"][0]["field"] == next(iter(bad))


def _edit(member: Member, body: dict) -> Response:
    return member.send("PATCH", f"/pets/{member.pet_id}", json=body)


def _registered_on(db: Session, member: Member, day: date) -> None:
    """등록한 지 시간이 지난 것처럼 나이 기준일을 옮긴다."""
    db.execute(update(Pet).where(Pet.id == member.pet_id).values(age_reference_date=day))
    db.commit()


def test_edit_changes_only_sent_fields(member: Member):
    before = member.get("/pets").json()["items"][0]
    today = today_kst().isoformat()
    edited = _edit(member, {"name": " 보리 ", "adopted_on": today})
    assert edited.status_code == 200
    assert edited.json() == before | {"name": "보리", "adopted_on": today}
    assert member.get("/pets").json()["items"] == [edited.json()]
    assert _edit(member, {}).json() == edited.json()


def test_edit_clears_dates_with_null(member: Member):
    birth = (today_kst() - timedelta(days=365 * 3 + 30)).isoformat()
    dated = _edit(member, {"birth_date": birth, "adopted_on": birth}).json()
    assert (dated["birth_date"], dated["adopted_on"], dated["display_age"]) == (birth, birth, "3살")
    cleared = _edit(member, {"birth_date": None, "adopted_on": None}).json()
    assert (cleared["birth_date"], cleared["adopted_on"]) == (None, None)
    assert cleared["display_age"] == "약 3살"


# 3살로 등록하고 2년이 지나 5살로 보일 때 다시 3살로 고치는 것처럼, 값이 같아도 기준일을 바꾼다.
@pytest.mark.parametrize("change", [{"age_value": 5}, {"age_unit": "month"}, {"age_value": 3}])
def test_edit_age_resets_reference_date(change: dict, member: Member, db: Session):
    old = today_kst() - timedelta(days=800)
    _registered_on(db, member, old)
    renamed = _edit(member, {"name": "보리"}).json()
    assert (renamed["age_reference_date"], renamed["display_age"]) == (old.isoformat(), "약 5살")
    assert _edit(member, change).json()["age_reference_date"] == today_kst().isoformat()


def test_edit_age_must_match_birth_date(member: Member):
    birth = (today_kst() - timedelta(days=365 * 6 + 30)).isoformat()
    wrong = _edit(member, {"birth_date": birth, "name": "보리"})
    assert (wrong.status_code, wrong.json()["error"]["code"]) == (400, "age_birth_mismatch")
    pet = member.get("/pets").json()["items"][0]
    assert (pet["name"], pet["birth_date"]) == ("초코", None)

    assert _edit(member, {"birth_date": birth, "age_value": 6}).json()["display_age"] == "6살"
    assert _edit(member, {"age_value": 2}).json()["error"]["code"] == "age_birth_mismatch"
    assert _edit(member, {"birth_date": None, "age_value": 2}).status_code == 200


def test_edit_birth_date_counts_time_since_registration(member: Member, db: Session):
    _registered_on(db, member, today_kst() - timedelta(days=365 * 3 + 30))
    birth = (today_kst() - timedelta(days=365 * 6 + 60)).isoformat()
    edited = _edit(member, {"birth_date": birth})
    assert (edited.status_code, edited.json()["display_age"]) == (200, "6살")


@pytest.mark.parametrize(
    "bad",
    [
        {"name": " "},
        {"name": None},
        {"species": "bird"},
        {"species": None},
        {"age_value": 481},
        {"age_value": None},
        {"age_unit": None},
        {"birth_date": "2999-01-01"},
        {"adopted_on": "2999-01-01"},
    ],
)
def test_bad_edit_is_400(bad: dict, member: Member):
    response = _edit(member, bad)
    assert (response.status_code, response.json()["error"]["code"]) == (400, "validation_error")
    assert response.json()["error"]["details"][0]["field"] == next(iter(bad))


def test_only_owner_can_edit(new_member: Callable[..., Member], browser: Callable[[], TestClient]):
    owner, other = new_member(), new_member()
    path = f"/pets/{owner.pet_id}"
    assert other.send("PATCH", path, json={"name": "남"}).status_code == 404
    assert browser().patch(f"/api/v1{path}", json={"name": "남"}).status_code == 401
    assert owner.client.patch(f"/api/v1{path}", json={"name": "남"}).status_code == 403
    assert owner.get("/pets").json()["items"][0]["name"] == "초코"


@pytest.mark.parametrize(
    ("value", "unit", "months_later", "shown"),
    [
        (11, "month", 0, "약 11개월"),
        (11, "month", 1, "약 1살"),
        (18, "month", 0, "약 1살"),
        (24, "month", 0, "약 2살"),
        (0, "month", 0, "약 0개월"),
        (1, "year", 12, "약 2살"),
    ],
)
def test_estimated_age(value: int, unit: str, months_later: int, shown: str):
    pet = Pet(age_value=value, age_unit=unit, age_reference_date=date(2026, 1, 15))
    today = date(2026 + (months_later // 12), 1 + months_later % 12, 15)
    assert display_age(pet, today) == shown


def test_short_month_counts_on_last_day():
    start = date(2026, 1, 31)
    assert full_months(start, date(2026, 2, 27)) == 0
    assert full_months(start, date(2026, 2, 28)) == 1
    assert full_months(start, date(2026, 3, 30)) == 1
    assert full_months(start, date(2026, 3, 31)) == 2
