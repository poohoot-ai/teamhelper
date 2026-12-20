"""반려동물 조회와 등록."""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import User
from app.core.clock import today_kst
from app.core.errors import ApiError, ErrorDetail
from app.pets import schemas
from app.pets.age import age_from_birth, display_age
from app.pets.models import Pet


def to_schema(pet: Pet) -> schemas.Pet:
    return schemas.Pet(
        id=pet.id,
        name=pet.name,
        species=pet.species,
        age_value=pet.age_value,
        age_unit=pet.age_unit,
        age_reference_date=pet.age_reference_date,
        birth_date=pet.birth_date,
        adopted_on=pet.adopted_on,
        display_age=display_age(pet, today_kst()),
        profile_photo_url=None,
    )


def list_pets(session: Session, user: User) -> list[schemas.Pet]:
    return [to_schema(pet) for pet in session.scalars(select(Pet).where(Pet.user_id == user.id))]


def create_pet(session: Session, user: User, body: schemas.PetCreate) -> schemas.Pet:
    """계정당 한 번만 등록한다. 반려동물을 지운 뒤에도 다시 등록할 수 없다(NFR-015)."""
    # 동시에 두 번 등록하지 못하도록 회원 행을 잠그고 최신 값을 읽는다.
    owner = session.scalars(
        select(User)
        .where(User.id == user.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).one()
    if owner.pet_registered_at is not None:
        raise ApiError("pet_already_registered")

    today = today_kst()
    if body.birth_date:
        actual = age_from_birth(body.birth_date, body.age_unit, today)
        if abs(actual - body.age_value) > 1:
            unit = "살" if body.age_unit == "year" else "개월"
            message = f"생년월일로 계산한 나이는 {actual}{unit}이에요. 입력한 나이를 확인해 주세요."
            detail = ErrorDetail(field="age_value", reason="생년월일과 맞지 않아요.")
            raise ApiError("age_birth_mismatch", message, [detail])

    pet = Pet(user_id=owner.id, age_reference_date=today, **body.model_dump())
    owner.pet_registered_at = datetime.now(UTC)
    session.add(pet)
    session.flush()
    return to_schema(pet)
