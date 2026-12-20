"""요청 ID와 요청 로그 (API 설계서 2.5, 2.11).

로그에는 요청 ID, 경로, 상태 코드, 처리 시간만 남긴다. 쿼리 문자열에는 소셜 로그인의
인증 코드가 들어올 수 있으므로 남기지 않고, uvicorn의 접속 로그도 끈다.
"""

import json
import logging
import re
import time
import traceback
import uuid

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.errors import error_json

logger = logging.getLogger("crumbie.request")
_VALID_REQUEST_ID = re.compile(r"[A-Za-z0-9._-]{1,100}")


def configure_logging(level: str) -> None:
    root = logging.getLogger("crumbie")
    root.setLevel(level.upper())
    if not root.handlers:
        root.addHandler(logging.StreamHandler())
    logging.getLogger("uvicorn.access").disabled = True


class RequestLogMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        given = Headers(scope=scope).get("x-request-id", "")
        request_id = given if _VALID_REQUEST_ID.fullmatch(given) else f"req_{uuid.uuid4().hex}"
        scope.setdefault("state", {})["request_id"] = request_id
        started = time.perf_counter()
        status_code: int | None = None

        async def send_with_id(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
                MutableHeaders(scope=message)["X-Request-ID"] = request_id
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        except Exception as exc:
            # 예외 문구에는 입력값이 섞일 수 있어 종류와 코드 위치만 남긴다.
            logger.error(
                json.dumps(
                    {
                        "request_id": request_id,
                        "error": type(exc).__name__,
                        "trace": [
                            f"{frame.filename}:{frame.lineno} {frame.name}"
                            for frame in traceback.extract_tb(exc.__traceback__)[-8:]
                        ],
                    }
                )
            )
            if status_code is not None:
                raise
            await error_json(request_id, "internal_error")(scope, receive, send_with_id)
        finally:
            logger.info(
                json.dumps(
                    {
                        "request_id": request_id,
                        "method": scope["method"],
                        "path": scope["path"],
                        "status": status_code,
                        "duration_ms": round((time.perf_counter() - started) * 1000, 1),
                    }
                )
            )
