"""모든 테이블 모델을 한 번에 불러온다. Alembic과 테스트가 전체 metadata를 볼 때 쓴다."""

from app.activities import models as activities
from app.albums import models as albums
from app.auth import models as auth
from app.chat import models as chat
from app.core import models as core
from app.core.db import Base
from app.feed import models as feed
from app.health import models as health
from app.knowledge import models as knowledge
from app.notifications import models as notifications
from app.pets import models as pets
from app.schedules import models as schedules

__all__ = [
    "Base",
    "activities",
    "albums",
    "auth",
    "chat",
    "core",
    "feed",
    "health",
    "knowledge",
    "notifications",
    "pets",
    "schedules",
]
