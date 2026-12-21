"""OpenAI 임베딩 (시스템 아키텍처 문서: text-embedding-3-small, 1536차원).

질문에서 뽑은 종, 대상, 일반 상황만 보낸다. 반려동물 이름이나 건강 기록은 보내지 않는다.
"""

from collections.abc import Sequence

import httpx

from app.ai.errors import AiTimeoutError, AiUnavailableError
from app.ai.interfaces import EMBEDDING_DIMENSIONS

_URL = "https://api.openai.com/v1/embeddings"


class OpenAiEmbedder:
    def __init__(self, api_key: str, model: str, timeout: float = 5.0) -> None:
        self._headers = {"Authorization": f"Bearer {api_key}"}
        self._model = model
        self._timeout = timeout

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        try:
            response = httpx.post(
                _URL,
                headers=self._headers,
                json={"model": self._model, "input": list(texts)},
                timeout=self._timeout,
            )
            response.raise_for_status()
            rows = sorted(response.json()["data"], key=lambda row: row["index"])
        except httpx.TimeoutException as error:
            raise AiTimeoutError from error
        except (httpx.HTTPError, ValueError, KeyError) as error:
            # 오류 문구에 요청 내용이나 키가 섞이지 않게 원인만 남긴다.
            raise AiUnavailableError(type(error).__name__) from None
        vectors = [row["embedding"] for row in rows]
        if len(vectors) != len(texts) or any(len(v) != EMBEDDING_DIMENSIONS for v in vectors):
            raise AiUnavailableError("unexpected embedding shape")
        return vectors
