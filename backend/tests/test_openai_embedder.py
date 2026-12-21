"""OpenAI 임베딩 테스트. 네트워크 없이 응답을 흉내 낸다."""

import httpx
import pytest

from app.ai.errors import AiTimeoutError, AiUnavailableError
from app.ai.fakes import FakeEmbedder
from app.ai.interfaces import EMBEDDING_DIMENSIONS
from app.ai.openai_embedder import OpenAiEmbedder
from app.ai.provider import get_ai_services
from app.core.config import get_settings


def _respond(monkeypatch: pytest.MonkeyPatch, result: object) -> list[dict]:
    calls: list[dict] = []

    def post(url: str, **request: object) -> httpx.Response:
        calls.append(request)
        if isinstance(result, Exception):
            raise result
        return httpx.Response(200, json=result, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", post)
    return calls


def test_openai_embedder_sends_only_the_text(monkeypatch: pytest.MonkeyPatch):
    vector = [0.0] * EMBEDDING_DIMENSIONS
    calls = _respond(monkeypatch, {"data": [{"index": 0, "embedding": vector}]})
    assert OpenAiEmbedder("key", "text-embedding-3-small").embed(["포도"]) == [vector]
    assert calls[0]["json"] == {"model": "text-embedding-3-small", "input": ["포도"]}


@pytest.mark.parametrize(
    ("result", "error"),
    [
        (httpx.ReadTimeout("slow"), AiTimeoutError),
        (httpx.ConnectError("down"), AiUnavailableError),
        ({"data": [{"index": 0, "embedding": [0.0, 1.0]}]}, AiUnavailableError),
    ],
)
def test_openai_embedder_failures_become_ai_errors(
    monkeypatch: pytest.MonkeyPatch, result: object, error: type[Exception]
):
    _respond(monkeypatch, result)
    with pytest.raises(error):
        OpenAiEmbedder("key", "text-embedding-3-small").embed(["포도"])


def test_openai_embedder_is_used_only_with_a_key(settings_env: pytest.MonkeyPatch):
    get_ai_services.cache_clear()
    assert isinstance(get_ai_services().embedder, FakeEmbedder)
    settings_env.setenv("OPENAI_API_KEY", "test-key")
    get_settings.cache_clear()
    get_ai_services.cache_clear()
    try:
        assert isinstance(get_ai_services().embedder, OpenAiEmbedder)
    finally:
        get_ai_services.cache_clear()
