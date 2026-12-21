"""파일 저장소 (DB 설계서 9장). 파일은 모두 비공개이며 API가 주인을 확인한 뒤 내려준다.

운영 환경에서 클라우드 저장소를 쓰게 되면 FileStorage를 지키는 구현만 추가한다.
"""

import os
import re
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Protocol

from fastapi import Depends

from app.core.config import get_settings

_KEY = re.compile(r"[a-z0-9-]+(?:/[a-z0-9-]+)*(?:\.[a-z0-9]+)?")


class FileStorage(Protocol):
    def save(self, key: str, data: bytes) -> None: ...

    def read(self, key: str) -> bytes:
        """없으면 FileNotFoundError."""
        ...

    def delete(self, key: str) -> None:
        """이미 없으면 그냥 넘어간다. 다시 시도해도 안전하다."""
        ...


class LocalStorage:
    def __init__(self, root: Path) -> None:
        self._root = root

    def _path(self, key: str) -> Path:
        if not _KEY.fullmatch(key):
            raise ValueError("invalid storage key")
        return self._root / key

    def save(self, key: str, data: bytes) -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        # 쓰다가 멈춘 파일이 남지 않도록 임시 파일에 쓰고 이름을 바꾼다.
        handle, temporary = tempfile.mkstemp(dir=path.parent)
        try:
            with os.fdopen(handle, "wb") as file:
                file.write(data)
            os.replace(temporary, path)
        except BaseException:
            Path(temporary).unlink(missing_ok=True)
            raise

    def read(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)


@lru_cache
def get_storage() -> FileStorage:
    return LocalStorage(get_settings().storage_dir)


StorageDep = Annotated[FileStorage, Depends(get_storage)]
