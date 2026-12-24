"""두 단계가 공유하는 Responses API. 한 요청에서 한 번만 호출한다."""

import json
from typing import Any

import httpx

from app.ai.errors import AiTimeoutError, AiUnavailableError

_URL = "https://api.openai.com/v1/responses"
_MODELS = {"function_call": ("gpt-6-luna", 320), "message": ("gpt-5.4-mini", 1600)}


def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def object_from(text: str) -> dict[str, Any]:
    try:
        obj = json.loads(text, object_pairs_hook=_unique)
        if isinstance(obj, dict):
            return obj
    except (ValueError, TypeError, RecursionError):
        pass
    raise AiUnavailableError("invalid_json")


class Responses:
    """서버에 등록된 키만 사용한다. 키나 본문, 모델 출력, SDK 오류를 로그에 쓰지 않는다."""

    def __init__(self, api_key: str, transport: httpx.BaseTransport | None = None, *,
                 intent_model: str = "gpt-6-luna", record_model: str = "gpt-5.4-mini") -> None:
        self._models = {"function_call": intent_model, "message": record_model}
        self._key = api_key
        self._transport = transport

    def call(
        self, kind: str, instructions: str, data: dict[str, Any], **options: Any
    ) -> dict[str, Any]:
        if not self._key or not self._key.isascii() or not self._key.isprintable() or " " in self._key:
            raise AiUnavailableError("missing_key")
        model, limit = self._models[kind], _MODELS[kind][1]
        if model not in {name for name, _ in _MODELS.values()}:
            raise AiUnavailableError("invalid_model")
        request = {
            "model": model,
            "instructions": instructions,
            "input": [{"role": "user", "content": json.dumps(data, ensure_ascii=False, separators=(",", ":"))}],
            "max_output_tokens": limit,
            "store": False,
            "reasoning": {"effort": "none"},
            **options,
        }
        try:
            with httpx.Client(
                transport=self._transport, timeout=15.0, trust_env=False, follow_redirects=False
            ) as client:
                response = client.post(
                    _URL, headers={"Authorization": f"Bearer {self._key}"}, json=request
                )
                response.raise_for_status()
        except httpx.TimeoutException:
            raise AiTimeoutError("timeout") from None
        except httpx.HTTPError:
            raise AiUnavailableError("provider") from None

        if len(response.content) > 128_000:
            raise AiUnavailableError("invalid_output")
        body = object_from(response.text)
        if body.get("status") != "completed" or body.get("error"):
            raise AiUnavailableError("incomplete")
        output = body.get("output")
        if not isinstance(output, list) or not all(isinstance(i, dict) for i in output):
            raise AiUnavailableError("invalid_output")
        # 모델의 추론 항목은 보관하거나 다음 요청으로 보내지 않는다.
        items = [i for i in output if i.get("type") != "reasoning"]
        if (
            len(items) != 1
            or items[0].get("type") != kind
            or items[0].get("status") not in (None, "completed")
        ):
            raise AiUnavailableError("unexpected_output")
        return items[0]
