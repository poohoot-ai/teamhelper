"""통합 피드·사진 요청·응답 모델 (API 설계서 5.5, 6.16~6.20)."""

import uuid
from datetime import date, datetime
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.core.errors import field_error
from app.core.schemas import ActivityType, PastDate, Ref, Tags
from app.feed.examples import ACTIVITY_LINK, CONFIRMATION, FEED_POST_UPDATE, PHOTO_UPDATE

PostContent = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]


class Photo(BaseModel):
    """사진 (6.16)"""

    id: uuid.UUID
    post_id: uuid.UUID | None
    position: int | None
    image_url: str
    thumbnail_url: str
    width: int
    height: int
    comment: str | None
    taken_on: date | None
    taken_source: Literal["user", "exif"] | None
    posted_at: datetime
    review_status: Literal["pending", "passed", "needs_check", "failed"]
    review_reason: str | None


class FeedPost(BaseModel):
    """피드 게시물 (6.17)"""

    id: uuid.UUID
    content: str | None
    photos: list[Photo]
    tags: list[str]
    activity_date: date
    activity_date_source: Literal["user", "posting_default"]
    posted_at: datetime
    activity: Ref | None


class PhotoGroup(BaseModel):
    """AI가 제안한 사진 그룹 (6.18)"""

    photo_ids: list[uuid.UUID]
    label: str
    content: str | None
    activity_type: ActivityType | None
    activity_key: str | None
    activity_date: date
    uncertain: bool


class PhotoUpload(BaseModel):
    """사진 업로드 (6.20)"""

    id: uuid.UUID
    status: Literal["reviewing", "awaiting_confirmation", "completed", "cancelled"]
    photos: list[Photo]
    reviewed_count: int
    groups: list[PhotoGroup]
    feed_posts: list[Ref]
    expires_at: datetime


class PhotoGroupInput(BaseModel):
    """보호자가 확인한 그룹 (6.19)"""

    photo_ids: list[uuid.UUID] = Field(min_length=1, max_length=10)
    content: PostContent | None = None
    activity_type: ActivityType | None = None
    activity_key: str | None = None
    activity_date: PastDate
    tags: Tags = Field(default_factory=list)


class PhotoConfirmation(BaseModel):
    """사진 그룹 확인 요청 (API-093). 업로드의 사진이 모두 들어 있는지는 3단계에서 DB로 확인한다."""

    model_config = ConfigDict(json_schema_extra={"example": CONFIRMATION})

    groups: list[PhotoGroupInput] = Field(min_length=1, max_length=10)

    @model_validator(mode="after")
    def _each_photo_once(self) -> Self:
        photo_ids = [photo_id for group in self.groups for photo_id in group.photo_ids]
        if len(photo_ids) != len(set(photo_ids)):
            raise field_error("groups", "사진 1장은 한 그룹에만 넣을 수 있어요.")
        return self


class FeedPostUpdate(BaseModel):
    """게시물 수정 요청 (API-086). 보낸 필드만 바꾸며, 보냈는지는 model_fields_set으로 확인한다."""

    model_config = ConfigDict(json_schema_extra={"example": FEED_POST_UPDATE})

    content: PostContent | None = None
    tags: Tags | None = None
    activity_date: PastDate | None = None
    update_linked_activity: bool | None = None

    @model_validator(mode="after")
    def _date_is_required_value(self) -> Self:
        if "activity_date" in self.model_fields_set and self.activity_date is None:
            raise field_error("activity_date", "활동일은 비울 수 없어요.")
        return self


class FeedMonth(BaseModel):
    """월별 개수 (6.29)"""

    month: str = Field(description="YYYY-MM")
    post_count: int
    photo_count: int


class PhotoUpdate(BaseModel):
    """사진 정보 수정 요청 (API-036). 보낸 필드만 바꾸며 null이면 지운다."""

    model_config = ConfigDict(json_schema_extra={"example": PHOTO_UPDATE})

    comment: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] | None = None
    taken_on: PastDate | None = None


class ActivityLink(BaseModel):
    """활동 연결 요청 (API-038)"""

    model_config = ConfigDict(json_schema_extra={"example": ACTIVITY_LINK})

    activity_id: uuid.UUID
