"""반려동물 등록과 나이 계산 테스트."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pytest
from sqlalchemy import delete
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
