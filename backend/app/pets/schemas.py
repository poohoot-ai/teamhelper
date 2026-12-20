"""반려동물 요청·응답 모델 (API 설계서 5.2.2, 6.4)."""

import uuid
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.core.schemas import PastDate
from app.pets.examples import PET_CREATE

Species = Literal["dog", "cat"]
AgeUnit = Literal["year", "month"]


class Pet(BaseModel):
    """반려동물 (6.4)"""

    id: uuid.UUID
    name: str
    species: Species
    age_value: int
    age_unit: AgeUnit
    age_reference_date: date
    birth_date: date | None
    adopted_on: date | None
    display_age: str
    profile_photo_url: str | None


class PetCreate(BaseModel):
    """반려동물 등록 요청 (API-017)"""

    model_config = ConfigDict(json_schema_extra={"example": PET_CREATE})

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]
    species: Species
    age_value: int = Field(ge=0, le=480)
    age_unit: AgeUnit
    birth_date: PastDate | None = None
    adopted_on: PastDate | None = None
