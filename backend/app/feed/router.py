"""통합 피드·사진 API (API-032, 035, 083, 085~087, 092~094)."""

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
from app.feed import posts, uploads
from app.feed.examples import FEED_POST, FEED_POSTS, PHOTO_UPLOAD
from app.feed.images import read_upload
from app.feed.schemas import FeedPost, FeedPostUpdate, PhotoConfirmation, PhotoUpload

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
