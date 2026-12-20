"""통합 피드·사진 API (API-032, 035, 083, 085~087, 092~094)."""

import uuid
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, File, Form, Query, UploadFile
from fastapi.responses import FileResponse

from app.core.errors import error_responses
from app.core.idempotency import IdempotencyKeyHeader
from app.core.schemas import CursorDep, DateRangeDep, Page, PastDate
from app.core.stub import example, stub_summary
from app.feed.examples import FEED_POST, FEED_POSTS, PHOTO_UPLOAD
from app.feed.schemas import FeedPost, FeedPostUpdate, PhotoConfirmation, PhotoUpload

router = APIRouter(prefix="/api/v1/pets/{pet_id}", tags=["feed"])

_STUB_PHOTO = Path(__file__).parent / "assets" / "stub_photo.jpg"


@router.post(
    "/photo-uploads",
    status_code=202,
    response_model=PhotoUpload,
    summary=stub_summary("API-032", "사진 올리기"),
    responses={
        202: example(PHOTO_UPLOAD),
        **error_responses(
            "file_too_large",
            "unsupported_file_type",
            access="OWNER",
            writes=True,
            idempotent=True,
        ),
    },
)
def upload_photos(
    pet_id: uuid.UUID,
    files: Annotated[
        list[UploadFile],
        File(min_length=1, max_length=10, description="JPEG·PNG·WebP, 1~10장, 장당 최대 10MB"),
    ],
    idempotency_key: IdempotencyKeyHeader,
    taken_on: Annotated[PastDate | None, Form(description="보호자가 입력한 촬영일")] = None,
) -> PhotoUpload:
    return PhotoUpload.model_validate(PHOTO_UPLOAD)


@router.get(
    "/photo-uploads/{upload_id}",
    response_model=PhotoUpload,
    summary=stub_summary("API-092", "사진 업로드 조회"),
    responses={200: example(PHOTO_UPLOAD), **error_responses(access="OWNER")},
)
def read_photo_upload(pet_id: uuid.UUID, upload_id: uuid.UUID) -> PhotoUpload:
    return PhotoUpload.model_validate(PHOTO_UPLOAD)


@router.post(
    "/photo-uploads/{upload_id}/confirmation",
    status_code=201,
    response_model=Page[FeedPost],
    summary=stub_summary("API-093", "사진 그룹 확인"),
    responses={
        201: example(FEED_POSTS),
        **error_responses("invalid_status", access="OWNER", writes=True, idempotent=True),
    },
)
def confirm_photo_groups(
    pet_id: uuid.UUID,
    upload_id: uuid.UUID,
    body: PhotoConfirmation,
    idempotency_key: IdempotencyKeyHeader,
) -> Page[FeedPost]:
    return Page[FeedPost].model_validate(FEED_POSTS)


@router.delete(
    "/photo-uploads/{upload_id}",
    status_code=204,
    summary=stub_summary("API-094", "사진 업로드 취소"),
    responses=error_responses("invalid_status", access="OWNER", writes=True),
)
def cancel_photo_upload(pet_id: uuid.UUID, upload_id: uuid.UUID) -> None:
    return None


@router.get(
    "/feed",
    response_model=Page[FeedPost],
    summary=stub_summary("API-083", "통합 피드 조회"),
    responses={200: example(FEED_POSTS), **error_responses(access="OWNER")},
)
def list_feed(pet_id: uuid.UUID, period: DateRangeDep, page: CursorDep) -> Page[FeedPost]:
    return Page[FeedPost].model_validate(FEED_POSTS)


@router.get(
    "/feed-posts/{post_id}",
    response_model=FeedPost,
    summary=stub_summary("API-085", "피드 게시물 조회"),
    responses={200: example(FEED_POST), **error_responses(access="OWNER")},
)
def read_feed_post(pet_id: uuid.UUID, post_id: uuid.UUID) -> FeedPost:
    return FeedPost.model_validate(FEED_POST)


@router.patch(
    "/feed-posts/{post_id}",
    response_model=FeedPost,
    summary=stub_summary("API-086", "피드 게시물 수정"),
    responses={
        200: example(FEED_POST),
        **error_responses("activity_date_choice_required", access="OWNER", writes=True),
    },
)
def update_feed_post(pet_id: uuid.UUID, post_id: uuid.UUID, body: FeedPostUpdate) -> FeedPost:
    return FeedPost.model_validate(FEED_POST)


@router.delete(
    "/feed-posts/{post_id}",
    status_code=204,
    summary=stub_summary("API-087", "피드 게시물 삭제"),
    responses=error_responses("activity_delete_choice_required", access="OWNER", writes=True),
)
def delete_feed_post(
    pet_id: uuid.UUID,
    post_id: uuid.UUID,
    delete_activity: Annotated[
        bool | None, Query(description="연결된 활동이 있으면 필수. 활동도 함께 지울지")
    ] = None,
) -> None:
    return None


@router.get(
    "/photos/{photo_id}/image",
    response_class=FileResponse,
    summary=stub_summary("API-035", "사진 파일 조회"),
    responses={
        200: {"content": {"image/jpeg": {}}, "description": "사진 파일"},
        **error_responses(access="OWNER"),
    },
)
def read_photo_image(
    pet_id: uuid.UUID,
    photo_id: uuid.UUID,
    size: Annotated[Literal["original", "thumbnail"], Query()] = "original",
) -> FileResponse:
    return FileResponse(_STUB_PHOTO, media_type="image/jpeg", headers={"Cache-Control": "private"})
