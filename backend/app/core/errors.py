"""공통 오류 형식과 오류 코드 (API 설계서 2.8~2.10)."""

from collections.abc import Sequence
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from pydantic_core import PydanticCustomError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.ai.errors import AiTimeoutError, AiUnavailableError

# 오류 코드: (상태 코드, 보호자에게 보여줄 기본 문구)
ERROR_CODES: dict[str, tuple[int, str]] = {
    "validation_error": (400, "입력한 내용을 확인해 주세요."),
    "consent_required": (400, "외부 AI로 보내는 데 동의하거나 직접 입력해 주세요."),
    "age_birth_mismatch": (400, "입력한 나이와 생년월일이 맞지 않아요."),
    "invalid_token": (400, "확인 링크가 만료됐거나 이미 사용됐어요."),
    "no_health_records": (400, "고른 기간에 건강기록이 없어요."),
    "no_photos": (400, "고른 조건에 맞는 사진이 없어요."),
    "unauthorized": (401, "로그인이 필요해요."),
    "token_expired": (401, "로그인이 만료됐어요."),
    "reauthentication_required": (401, "본인 확인이 필요해요."),
    "csrf_failed": (403, "새로고침한 뒤 다시 시도해 주세요."),
    "not_found": (404, "찾을 수 없어요."),
    "pet_already_registered": (409, "반려동물은 1마리만 등록할 수 있어요."),
    "pet_required": (409, "반려동물을 먼저 등록해 주세요."),
    "idempotency_key_reused": (409, "같은 키로 다른 내용을 보냈어요."),
    "request_in_progress": (409, "같은 요청을 처리하고 있어요. 잠시 뒤 다시 시도해 주세요."),
    "action_expired": (409, "이미 답했거나 지나간 버튼이에요."),
    "activity_date_choice_required": (409, "연결된 활동의 날짜도 바꿀지 골라 주세요."),
    "duplicate_visit": (409, "같은 날, 같은 병원의 진료 기록이 있어요."),
    "same_visit_choice_required": (409, "같은 방문인지 골라 주세요."),
    "activity_delete_choice_required": (409, "연결된 활동도 지울지 골라 주세요."),
    "invalid_status": (409, "지금 상태에서는 할 수 없어요."),
    "album_in_progress": (409, "이미 만들고 있는 앨범이 있어요."),
    "weight_date_conflict": (409, "그 날짜에 다른 몸무게 기록이 있어요."),
    "album_expired": (410, "앨범 보관 기간이 끝났어요."),
    "file_too_large": (413, "파일이 너무 커요."),
    "unsupported_file_type": (415, "지원하지 않는 파일 형식이에요."),
    "too_many_requests": (429, "요청이 너무 많아요. 잠시 뒤 다시 시도해 주세요."),
    "internal_error": (500, "문제가 생겼어요. 잠시 뒤 다시 시도해 주세요."),
    "ai_unavailable": (503, "AI 서비스를 쓸 수 없어요. 저장되지 않았어요."),
    "ai_timeout": (504, "AI 응답이 늦어지고 있어요. 저장되지 않았어요."),
}

_CODE_BY_STATUS = {
    401: "unauthorized",
    403: "csrf_failed",
    404: "not_found",
    413: "file_too_large",
    415: "unsupported_file_type",
    429: "too_many_requests",
    503: "ai_unavailable",
    504: "ai_timeout",
}

# 입력값 자체는 응답에 다시 담지 않는다.
_REASONS = {
    "missing": "필수 항목이에요.",
    "string_too_short": "너무 짧아요.",
    "string_too_long": "너무 길어요.",
    "too_short": "개수가 부족해요.",
    "too_long": "개수가 너무 많아요.",
    "greater_than": "값이 너무 작아요.",
    "greater_than_equal": "값이 너무 작아요.",
    "less_than": "값이 너무 커요.",
    "less_than_equal": "값이 너무 커요.",
    "literal_error": "정해진 값만 쓸 수 있어요.",
    "json_invalid": "JSON 형식이 아니에요.",
}
_FIELD_ERROR = "crumbie_field_error"


class ErrorDetail(BaseModel):
    field: str
    reason: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[ErrorDetail]
    request_id: str


class ErrorResponse(BaseModel):
    error: ErrorBody


class ApiError(HTTPException):
    """오류 코드로 응답을 끝낸다. 예: raise ApiError("not_found")"""

    def __init__(
        self,
        code: str,
        message: str | None = None,
        details: Sequence[ErrorDetail] = (),
        headers: dict[str, str] | None = None,
    ) -> None:
        status_code, default_message = ERROR_CODES[code]
        super().__init__(status_code, message or default_message, headers)
        self.code = code
        self.details = list(details)


def field_error(field: str, reason: str) -> PydanticCustomError:
    """모델 전체를 검사하다가 특정 필드의 오류로 알릴 때 쓴다."""
    return PydanticCustomError(_FIELD_ERROR, reason, {"field": field})


def error_json(
    request_id: str,
    code: str,
    message: str | None = None,
    details: Sequence[ErrorDetail] = (),
    status_code: int | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    default_status, default_message = ERROR_CODES[code]
    body = ErrorResponse(
        error=ErrorBody(
            code=code,
            message=message or default_message,
            details=list(details),
            request_id=request_id,
        )
    )
    return JSONResponse(body.model_dump(), status_code or default_status, headers)


def _request_id(request: Request) -> str:
    return request.state.request_id


def _detail(error: dict[str, Any]) -> ErrorDetail:
    location = [str(part) for part in error["loc"]]
    if len(location) > 1 and location[0] in {"body", "query", "path", "header", "cookie"}:
        location = location[1:]
    if error["type"] == "json_invalid":
        location = ["body"]
    if error["type"] == _FIELD_ERROR:
        prefix = [] if location == ["body"] else location
        return ErrorDetail(field=".".join([*prefix, error["ctx"]["field"]]), reason=error["msg"])
    return ErrorDetail(
        field=".".join(location),
        reason=_REASONS.get(error["type"], "형식이 올바르지 않아요."),
    )


async def _handle_validation(request: Request, exc: RequestValidationError) -> JSONResponse:
    details = [_detail(error) for error in exc.errors()]
    return error_json(_request_id(request), "validation_error", details=details)


async def _handle_http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    headers = dict(exc.headers) if exc.headers else None
    if isinstance(exc, ApiError):
        return error_json(_request_id(request), exc.code, exc.detail, exc.details, headers=headers)
    fallback = "internal_error" if exc.status_code >= 500 else "validation_error"
    code = _CODE_BY_STATUS.get(exc.status_code, fallback)
    return error_json(_request_id(request), code, status_code=exc.status_code, headers=headers)


async def _handle_ai_unavailable(request: Request, exc: AiUnavailableError) -> JSONResponse:
    return error_json(_request_id(request), "ai_unavailable")


async def _handle_ai_timeout(request: Request, exc: AiTimeoutError) -> JSONResponse:
    return error_json(_request_id(request), "ai_timeout")


def register_error_handlers(app: FastAPI) -> None:
    """예상하지 못한 오류(500)는 요청 ID를 함께 다루는 RequestLogMiddleware가 처리한다."""
    app.add_exception_handler(RequestValidationError, _handle_validation)
    app.add_exception_handler(StarletteHTTPException, _handle_http)
    app.add_exception_handler(AiUnavailableError, _handle_ai_unavailable)
    app.add_exception_handler(AiTimeoutError, _handle_ai_timeout)


def error_responses(
    *codes: str,
    access: Literal["PUBLIC", "USER", "OWNER"],
    writes: bool = False,
    idempotent: bool = False,
) -> dict[int | str, dict[str, Any]]:
    """OpenAPI에 적을 오류 목록. 2.10절의 공통 오류를 권한에 맞춰 더한다."""
    names = [*codes, "internal_error"]
    if access != "PUBLIC":
        names += ["unauthorized", "token_expired"]
        if writes:
            names.append("csrf_failed")
    if access == "OWNER":
        names += ["not_found", "validation_error"]
    if idempotent:
        names += ["validation_error", "idempotency_key_reused", "request_in_progress"]
    grouped: dict[int, list[str]] = {}
    for name in dict.fromkeys(names):
        grouped.setdefault(ERROR_CODES[name][0], []).append(name)
    return {
        status: {"model": ErrorResponse, "description": ", ".join(grouped[status])}
        for status in sorted(grouped)
    }
