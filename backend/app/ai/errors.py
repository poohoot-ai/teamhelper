"""AI 호출 실패. HTTP 응답(503, 504)으로 바꾸는 일은 core/errors.py가 맡는다."""


class AiError(Exception):
    """오류 문구에 프롬프트나 개인 기록을 넣지 않는다."""


class AiUnavailableError(AiError):
    """서비스 장애 또는 비용 한도 도달."""


class AiTimeoutError(AiError):
    """응답 시간 초과."""
