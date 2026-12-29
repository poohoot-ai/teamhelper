"""통합 피드·사진 API (API-032~039, 083~087, 092~094)."""

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, File, Form, Query, Request, Response, UploadFile
from fastapi.responses import JSONResponse

from app.core.db import SessionDep
from app.core.errors import ApiError, error_responses
from app.core.idempotency import IdempotencyKeyHeader, hash_request, run_once
from app.core.schemas import CursorDep, DateRangeDep, Page, PastDate
from app.core.security import CurrentUser, OwnedPet
from app.core.storage import StorageDep
from app.core.stub import example
from app.feed import photos, posts, uploads
from app.feed.examples import (
    FEED_MONTHS,
    FEED_POST,
    FEED_POSTS,
    PHOTO,
    PHOTO_UPLOAD,
    PHOTOS,
    UPDATED_PHOTO,
)
from app.feed.images import read_upload
from app.feed.schemas import (
    ActivityLink,
    FeedMonth,
    FeedPost,
    FeedPostUpdate,
    Photo,
    PhotoConfirmation,
    PhotoUpdate,
    PhotoUpload,
)

router = APIRouter(prefix="/api/v1/pets/{pet_id}", tags=["feed"])


@router.post(
    "/photo-uploads",
    status_code=202,
    response_model=PhotoUpload,
    summary="사진 올리기 (API-032)",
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
    pet: OwnedPet,
    files: Annotated[
        list[UploadFile],
        File(min_length=1, max_length=10, description="JPEG·PNG·WebP, 1~10장, 장당 최대 10MB"),
    ],
    idempotency_key: IdempotencyKeyHeader,
    request: Request,
    session: SessionDep,
    storage: StorageDep,
    taken_on: Annotated[PastDate | None, Form(description="보호자가 입력한 촬영일")] = None,
) -> JSONResponse:
    contents = [read_upload(file) for file in files]
    request_hash = hash_request("POST", request.url.path, str(taken_on).encode(), *contents)
    saved_keys: list[str] = []
    try:
        saved = run_once(
            session,
            pet.user_id,
            idempotency_key,
            request_hash,
            lambda tx: (
                202,
                uploads.create_upload(tx, pet, contents, taken_on, storage, saved_keys),
            ),
        )
    except BaseException:
        for key in saved_keys:
            storage.delete(key)
        raise
    return saved.to_response()


@router.get(
    "/photo-uploads/{upload_id}",
    response_model=PhotoUpload,
    summary="사진 업로드 조회 (API-092)",
    responses={200: example(PHOTO_UPLOAD), **error_responses(access="OWNER")},
)
def read_photo_upload(pet: OwnedPet, upload_id: uuid.UUID, session: SessionDep) -> PhotoUpload:
    return uploads.read_upload(session, pet, upload_id)


@router.post(
    "/photo-uploads/{upload_id}/confirmation",
    status_code=201,
    response_model=Page[FeedPost],
    summary="사진 그룹 확인 (API-093)",
    responses={
        201: example(FEED_POSTS),
        **error_responses("invalid_status", access="OWNER", writes=True, idempotent=True),
    },
)
def confirm_photo_groups(
    pet: OwnedPet,
    upload_id: uuid.UUID,
    body: PhotoConfirmation,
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
        lambda tx: (
            201,
            Page[FeedPost](
                items=uploads.confirm_upload(tx, user, pet, upload_id, body), next_cursor=None
            ),
        ),
    ).to_response()


@router.delete(
    "/photo-uploads/{upload_id}",
    status_code=204,
    summary="사진 업로드 취소 (API-094)",
    responses=error_responses("invalid_status", access="OWNER", writes=True),
)
def cancel_photo_upload(pet: OwnedPet, upload_id: uuid.UUID, session: SessionDep) -> None:
    uploads.cancel_upload(session, pet, upload_id)


@router.get(
    "/feed",
    response_model=Page[FeedPost],
    summary="통합 피드 조회 (API-083)",
    responses={200: example(FEED_POSTS), **error_responses(access="OWNER")},
)
def list_feed(
    pet: OwnedPet, period: DateRangeDep, page: CursorDep, session: SessionDep
) -> Page[FeedPost]:
    return posts.list_feed(session, pet, period, page)


@router.get(
    "/feed/months",
    response_model=Page[FeedMonth],
    summary="피드 월별 개수 조회 (API-084)",
    responses={200: example(FEED_MONTHS), **error_responses(access="OWNER")},
)
def list_feed_months(pet: OwnedPet, session: SessionDep) -> Page[FeedMonth]:
    return Page[FeedMonth](items=posts.list_months(session, pet), next_cursor=None)


@router.get(
    "/feed-posts/{post_id}",
    response_model=FeedPost,
    summary="피드 게시물 조회 (API-085)",
    responses={200: example(FEED_POST), **error_responses(access="OWNER")},
)
def read_feed_post(pet: OwnedPet, post_id: uuid.UUID, session: SessionDep) -> FeedPost:
    return posts.read_post(session, pet, post_id)


@router.patch(
    "/feed-posts/{post_id}",
    response_model=FeedPost,
    summary="피드 게시물 수정 (API-086)",
    responses={
        200: example(FEED_POST),
        **error_responses("activity_date_choice_required", access="OWNER", writes=True),
    },
)
def update_feed_post(
    pet: OwnedPet, post_id: uuid.UUID, body: FeedPostUpdate, session: SessionDep
) -> FeedPost:
    return posts.update_post(session, pet, post_id, body)


@router.delete(
    "/feed-posts/{post_id}",
    status_code=204,
    summary="피드 게시물 삭제 (API-087)",
    responses=error_responses("activity_delete_choice_required", access="OWNER", writes=True),
)
def delete_feed_post(
    pet: OwnedPet,
    post_id: uuid.UUID,
    session: SessionDep,
    delete_activity: Annotated[
        bool | None, Query(description="연결된 활동이 있으면 필수. 활동도 함께 지울지")
    ] = None,
) -> None:
    posts.delete_post(session, pet, post_id, delete_activity)


@router.put(
    "/feed-posts/{post_id}/activity",
    response_model=FeedPost,
    summary="게시물에 활동 연결 (API-038)",
    responses={200: example(FEED_POST), **error_responses(access="OWNER", writes=True)},
)
def link_activity(
    pet: OwnedPet, post_id: uuid.UUID, body: ActivityLink, session: SessionDep
) -> FeedPost:
    return posts.link_activity(session, pet, post_id, body.activity_id)


@router.delete(
    "/feed-posts/{post_id}/activity",
    status_code=204,
    summary="게시물의 활동 연결 해제 (API-039)",
    responses=error_responses(access="OWNER", writes=True),
)
def unlink_activity(pet: OwnedPet, post_id: uuid.UUID, session: SessionDep) -> None:
    posts.unlink_activity(session, pet, post_id)


@router.get(
    "/photos",
    response_model=Page[Photo],
    summary="사진 목록 조회 (API-033)",
    responses={200: example(PHOTOS), **error_responses(access="OWNER")},
)
def list_photos(pet: OwnedPet, page: CursorDep, session: SessionDep) -> Page[Photo]:
    return photos.list_photos(session, pet, page)


@router.get(
    "/photos/{photo_id}",
    response_model=Photo,
    summary="사진 상세 조회 (API-034)",
    responses={200: example(PHOTO), **error_responses(access="OWNER")},
)
def read_photo(pet: OwnedPet, photo_id: uuid.UUID, session: SessionDep) -> Photo:
    return photos.read_photo(session, pet, photo_id)


@router.patch(
    "/photos/{photo_id}",
    response_model=Photo,
    summary="사진 정보 수정 (API-036)",
    responses={200: example(UPDATED_PHOTO), **error_responses(access="OWNER", writes=True)},
)
def update_photo(
    pet: OwnedPet, photo_id: uuid.UUID, body: PhotoUpdate, session: SessionDep
) -> Photo:
    return photos.update_photo(session, pet, photo_id, body)


@router.delete(
    "/photos/{photo_id}",
    status_code=204,
    summary="사진 삭제 (API-037)",
    responses=error_responses(access="OWNER", writes=True),
)
def delete_photo(pet: OwnedPet, photo_id: uuid.UUID, session: SessionDep) -> None:
    photos.delete_photo(session, pet, photo_id)


@router.get(
    "/photos/{photo_id}/image",
    response_class=Response,
    summary="사진 파일 조회 (API-035)",
    responses={
        200: {"content": {"image/jpeg": {}}, "description": "사진 파일"},
        **error_responses(access="OWNER"),
    },
)
def read_photo_image(
    pet: OwnedPet,
    photo_id: uuid.UUID,
    session: SessionDep,
    storage: StorageDep,
    size: Annotated[Literal["original", "thumbnail"], Query()] = "original",
) -> Response:
    key = posts.photo_file_key(session, pet, photo_id, thumbnail=size == "thumbnail")
    try:
        data = storage.read(key)
    except FileNotFoundError as exc:
        raise ApiError("not_found") from exc
    headers = {"Cache-Control": "private", "X-Content-Type-Options": "nosniff"}
    return Response(data, media_type="image/jpeg", headers=headers)
