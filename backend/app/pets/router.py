"""반려동물 API (API-016, 017)."""

from fastapi import APIRouter

from app.core.errors import error_responses
from app.core.idempotency import IdempotencyKeyHeader
from app.core.schemas import Page
from app.core.stub import example, stub_summary
from app.pets.examples import PET, PETS
from app.pets.schemas import Pet, PetCreate

router = APIRouter(prefix="/api/v1/pets", tags=["pets"])


@router.get(
    "",
    response_model=Page[Pet],
    summary=stub_summary("API-016", "반려동물 조회"),
    responses={200: example(PETS), **error_responses(access="USER")},
)
def list_pets() -> Page[Pet]:
    return Page[Pet].model_validate(PETS)


@router.post(
    "",
    status_code=201,
    response_model=Pet,
    summary=stub_summary("API-017", "반려동물 등록"),
    responses={
        201: example(PET),
        **error_responses(
            "pet_already_registered",
            "age_birth_mismatch",
            access="USER",
            writes=True,
            idempotent=True,
        ),
    },
)
def create_pet(body: PetCreate, idempotency_key: IdempotencyKeyHeader) -> Pet:
    return Pet.model_validate(PET)
