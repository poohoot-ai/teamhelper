"""활동 요청·응답 모델 (API 설계서 5.4, 6.15)."""

import re
import uuid
from datetime import date, datetime, time
from typing import Annotated, Any, Literal, Self

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    PlainSerializer,
    StringConstraints,
    WithJsonSchema,
    model_validator,
)

from app.activities.examples import ACTIVITY_UPDATE
from app.core.schemas import ActivityType, PastDate, Ref, field_error

TimeOfDay = Literal["morning", "afternoon", "evening"]

_CLOCK = re.compile(r"([01][0-9]|2[0-3]):[0-5][0-9]")


def _parse_clock(value: Any) -> Any:
    if isinstance(value, time):
        return value
    if not isinstance(value, str) or not _CLOCK.fullmatch(value):
        raise ValueError("HH:MM")
    return time.fromisoformat(value)


# 한국 시각 "HH:MM". 초와 시간대는 받지 않는다.
ClockTime = Annotated[
    time,
    BeforeValidator(_parse_clock),
    PlainSerializer(lambda value: value.strftime("%H:%M"), return_type=str, when_used="json"),
    WithJsonSchema({"type": "string", "pattern": f"^{_CLOCK.pattern}$"}),
]


class Activity(BaseModel):
    """활동 (6.15)"""

    id: uuid.UUID
    activity_type: ActivityType
    title: str
    description: str | None
    occurred_on: date
    date_source: Literal["user", "posting_default", "document"]
    time_of_day: TimeOfDay | None
    occurred_time: ClockTime | None
    posted_at: datetime
    input_source: Literal["text", "voice", "document"]
    feed_posts: list[Ref]


class ActivityUpdate(BaseModel):
    """활동 수정 요청 (API-030). 보낸 필드만 바꾸며, 설명·시간대·시각은 null로 지운다."""

    model_config = ConfigDict(json_schema_extra={"example": ACTIVITY_UPDATE})

    activity_type: ActivityType | None = None
    title: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)] | None
    ) = None
    description: (
        Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] | None
    ) = None
    occurred_on: PastDate | None = None
    time_of_day: TimeOfDay | None = None
    occurred_time: ClockTime | None = None

    @model_validator(mode="after")
    def _required_values(self) -> Self:
        for field in ("activity_type", "title", "occurred_on"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise field_error(field, "비울 수 없는 항목이에요.")
        return self
