"""반려동물 나이 계산 (FR-010)."""

from datetime import date

from app.pets.models import Pet
from app.pets.schemas import AgeUnit


def full_months(start: date, end: date) -> int:
    """지난 개월 수. 같은 날짜가 없는 달은 말일에 한 달이 찬 것으로 본다(1/31 → 2/28)."""
    months = (end.year - start.year) * 12 + end.month - start.month
    end_is_last_day = (date.fromordinal(end.toordinal() + 1)).month != end.month
    if end.day < start.day and not end_is_last_day:
        months -= 1
    return max(months, 0)


def age_from_birth(birth_date: date, unit: AgeUnit, today: date) -> int:
    months = full_months(birth_date, today)
    return months // 12 if unit == "year" else months


def display_age(pet: Pet, today: date) -> str:
    """생년월일이 없으면 입력한 나이에 지난 개월을 더하고 '약'을 붙인다."""
    if pet.birth_date:
        prefix, months = "", full_months(pet.birth_date, today)
    else:
        entered = pet.age_value * (12 if pet.age_unit == "year" else 1)
        prefix, months = "약 ", entered + full_months(pet.age_reference_date, today)
    return f"{prefix}{months}개월" if months < 12 else f"{prefix}{months // 12}살"
