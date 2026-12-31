"""파일 저장소 (DB 설계서 9장). 파일은 모두 비공개이며 API가 주인을 확인한 뒤 내려준다.

운영 환경에서 클라우드 저장소를 쓰게 되면 FileStorage를 지키는 구현만 추가한다.
"""

import logging
import os
import re
import tempfile
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Protocol

from fastapi import Depends

from app.core.config import get_settings

logger = logging.getLogger("crumbie.storage")

# 진료 문서처럼 처리하는 동안만 두는 파일. 사진(photos/)과 섞이지 않게 여기에만 둔다.
TEMP_FOLDER = "temp"
_KEY = re.compile(r"[a-z0-9-]+(?:/[a-z0-9-]+)*(?:\.[a-z0-9]+)?")


class FileStorage(Protocol):
    def save(self, key: str, data: bytes) -> None: ...

    def read(self, key: str) -> bytes:
        """없으면 FileNotFoundError."""
        ...

    def delete(self, key: str) -> None:
        """이미 없으면 그냥 넘어간다. 다시 시도해도 안전하다."""
        ...

    def delete_temp_before(self, cutoff: datetime) -> int:
        """cutoff보다 먼저 저장한 임시 파일을 지우고 개수를 준다. 다른 파일은 건드리지 않는다.

        처리하던 서버가 꺼지면 DB에 경로가 없는 임시 파일이 남을 수 있어 저장소를 직접 살핀다.
        """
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

    def delete_temp_before(self, cutoff: datetime) -> int:
        count, limit = 0, cutoff.timestamp()
        for path in (self._root / TEMP_FOLDER).rglob("*"):
            try:
                if path.is_file() and path.stat().st_mtime < limit:
                    path.unlink()
                    count += 1
            except FileNotFoundError:  # 그사이 처리가 끝나 지워졌다.
                continue
            except OSError as error:  # 하나를 못 지워도 나머지는 지운다. 다음 정리 때 다시 한다.
                logger.warning("temp file not deleted: %s", type(error).__name__)
        return count


@lru_cache
def get_storage() -> FileStorage:
    return LocalStorage(get_settings().storage_dir)


StorageDep = Annotated[FileStorage, Depends(get_storage)]
