"""반려동물 요청·응답 모델 (API 설계서 5.2.2, 6.4)."""

import uuid
from datetime import date
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.core.schemas import PastDate, field_error
from app.pets.examples import PET_CREATE

Species = Literal["dog", "cat"]
AgeUnit = Literal["year", "month"]
PetName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]
AgeValue = Annotated[int, Field(ge=0, le=480)]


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

    name: PetName
    species: Species
    age_value: AgeValue
    age_unit: AgeUnit
    birth_date: PastDate | None = None
    adopted_on: PastDate | None = None


class PetUpdate(BaseModel):
    """반려동물 수정 요청 (API-018). 보낸 필드만 바꾸며, 보냈는지는 model_fields_set으로 확인한다."""

    model_config = ConfigDict(json_schema_extra={"example": PET_CREATE})

    name: PetName | None = None
    species: Species | None = None
    age_value: AgeValue | None = None
    age_unit: AgeUnit | None = None
    birth_date: PastDate | None = None
    adopted_on: PastDate | None = None

    @model_validator(mode="after")
    def _only_dates_can_be_cleared(self) -> Self:
        for field in ("name", "species", "age_value", "age_unit"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise field_error(field, "비울 수 없는 항목이에요.")
        return self
