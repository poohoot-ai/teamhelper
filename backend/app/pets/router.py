"""반려동물 API (API-016, 017, 018)."""

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.core.db import SessionDep
from app.core.errors import error_responses
from app.core.idempotency import IdempotencyKeyHeader, hash_request, run_once
from app.core.schemas import Page
from app.core.security import CurrentUser, OwnedPet
from app.core.stub import example
from app.pets import service
from app.pets.examples import PET, PETS
from app.pets.schemas import Pet, PetCreate, PetUpdate

router = APIRouter(prefix="/api/v1/pets", tags=["pets"])


@router.get(
    "",
    response_model=Page[Pet],
    summary="반려동물 조회 (API-016)",
    responses={200: example(PETS), **error_responses(access="USER")},
)
def list_pets(user: CurrentUser, session: SessionDep) -> Page[Pet]:
    return Page[Pet](items=service.list_pets(session, user), next_cursor=None)


@router.post(
    "",
    status_code=201,
    response_model=Pet,
    summary="반려동물 등록 (API-017)",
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
def create_pet(
    body: PetCreate,
    idempotency_key: IdempotencyKeyHeader,
    request: Request,
    user: CurrentUser,
    session: SessionDep,
) -> JSONResponse:
    request_hash = hash_request("POST", request.url.path, body.model_dump_json().encode())
    return run_once(
        session,
        user.id,
        idempotency_key,
        request_hash,
        lambda tx: (201, service.create_pet(tx, user, body)),
    ).to_response()


@router.patch(
    "/{pet_id}",
    response_model=Pet,
    summary="반려동물 수정 (API-018)",
    responses={
        200: example(PET),
        **error_responses("age_birth_mismatch", access="OWNER", writes=True),
    },
)
def update_pet(pet: OwnedPet, body: PetUpdate, session: SessionDep) -> Pet:
    return service.update_pet(session, pet, body)
