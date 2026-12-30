"""홈 요약 API (API-019)."""

from fastapi import APIRouter

from app.core.db import SessionDep
from app.core.errors import error_responses
from app.core.security import OwnedPet
from app.core.stub import example
from app.home import service
from app.home.examples import HOME
from app.home.schemas import Home

router = APIRouter(prefix="/api/v1/pets/{pet_id}", tags=["home"])


@router.get(
    "/home",
    response_model=Home,
    summary="홈 요약 조회 (API-019)",
    responses={200: example(HOME), **error_responses(access="OWNER")},
)
def read_home(pet: OwnedPet, session: SessionDep) -> Home:
    return service.read_home(session, pet)
