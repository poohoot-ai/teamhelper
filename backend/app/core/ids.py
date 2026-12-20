"""기본 키로 쓰는 UUID v7 생성 (DB 설계서 2장)."""

import os
import time
import uuid


def uuid7() -> uuid.UUID:
    """앞 48비트가 밀리초 시각이라 만든 순서대로 정렬되는 UUID를 만든다 (RFC 9562)."""
    value = (time.time_ns() // 1_000_000) << 80 | int.from_bytes(os.urandom(10), "big")
    value = value & ~(0xF << 76) | 0x7 << 76
    value = value & ~(0x3 << 62) | 0x2 << 62
    return uuid.UUID(int=value)
