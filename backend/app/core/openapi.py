"""OpenAPI 문서를 실제 응답과 맞춘다 (API 설계서 2.9: 422 대신 400)."""

from typing import Any

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi


def use_crumbie_openapi(app: FastAPI) -> None:
    def build() -> dict[str, Any]:
        if app.openapi_schema is None:
            schema = get_openapi(title=app.title, version=app.version, routes=app.routes)
            schema.setdefault("components", {}).setdefault("schemas", {})
            for path in schema["paths"].values():
                for operation in path.values():
                    if operation["responses"].pop("422", None) is not None:
                        operation["responses"].setdefault("400", _VALIDATION_ERROR)
            for name in ("HTTPValidationError", "ValidationError"):
                schema["components"]["schemas"].pop(name, None)
            app.openapi_schema = schema
        return app.openapi_schema

    app.openapi = build  # type: ignore[method-assign]


_VALIDATION_ERROR = {
    "description": "validation_error",
    "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ErrorResponse"}}},
}
