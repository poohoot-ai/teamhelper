"""여러 도메인이 함께 쓰는 입력·응답 모델 (API 설계서 2.6, 2.7, 6.1)."""

import uuid
from datetime import date
from decimal import Decimal
from typing import Annotated, Generic, Literal, TypeVar

from fastapi import Depends, Query
from pydantic import AfterValidator, BaseModel, Field, PlainSerializer, WithJsonSchema

from app.core.clock import today_kst
from app.core.errors import ApiError, ErrorDetail, field_error

T = TypeVar("T")

ActivityType = Literal["walk", "vet", "grooming", "other"]


def _not_future(value: date) -> date:
    if value > today_kst():
        raise ValueError("future date")
    return value


PastDate = Annotated[date, AfterValidator(_not_future), Field(description="오늘(한국 시각)까지")]

WeightKg = Annotated[
    Decimal,
    Field(gt=0, le=150, decimal_places=2),
    PlainSerializer(float, return_type=float, when_used="json"),
    WithJsonSchema({"type": "number", "exclusiveMinimum": 0, "maximum": 150}),
]


def _unique_tags(tags: list[str]) -> list[str]:
    return list(dict.fromkeys(tags))


Tag = Annotated[str, Field(min_length=1, max_length=20)]
Tags = Annotated[list[Tag], Field(max_length=10), AfterValidator(_unique_tags)]


class Ref(BaseModel):
    """기록 참조 (6.1)"""

    type: Literal[
        "activity",
        "feed_post",
        "photo",
        "weight",
        "health_note",
        "medical_visit",
        "medical_document",
        "schedule",
        "occurrence",
        "album",
    ]
    id: uuid.UUID
    date: date | None


class Page(BaseModel, Generic[T]):
    """목록 응답 (2.6). next_cursor가 null이면 마지막 페이지이다."""

    items: list[T]
    next_cursor: str | None


class CursorQuery(BaseModel):
    limit: int
    cursor: str | None


def _cursor_query(
    limit: Annotated[int, Query(ge=1, le=100, description="한 번에 받을 개수")] = 20,
    cursor: Annotated[str | None, Query(description="직전 응답의 next_cursor")] = None,
) -> CursorQuery:
    return CursorQuery(limit=limit, cursor=cursor)


class DateRangeQuery(BaseModel):
    date_from: date | None
    date_to: date | None


def _date_range_query(
    date_from: Annotated[date | None, Query(description="시작일")] = None,
    date_to: Annotated[date | None, Query(description="종료일")] = None,
) -> DateRangeQuery:
    if date_from and date_to and date_to < date_from:
        detail = ErrorDetail(field="date_to", reason="시작일과 같거나 이후여야 해요.")
        raise ApiError("validation_error", details=[detail])
    return DateRangeQuery(date_from=date_from, date_to=date_to)


CursorDep = Annotated[CursorQuery, Depends(_cursor_query)]
DateRangeDep = Annotated[DateRangeQuery, Depends(_date_range_query)]

__all__ = [
    "ActivityType",
    "CursorDep",
    "DateRangeDep",
    "Page",
    "PastDate",
    "Ref",
    "Tag",
    "Tags",
    "WeightKg",
    "field_error",
]
