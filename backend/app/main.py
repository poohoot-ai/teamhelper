from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.activities.router import router as activities_router
from app.auth.router import me_router
from app.auth.router import router as auth_router
from app.chat.router import router as chat_router
from app.core.config import get_settings
from app.core.errors import register_error_handlers
from app.core.health import router as health_router
from app.core.openapi import use_crumbie_openapi
from app.core.request_log import RequestLogMiddleware, configure_logging
from app.feed.router import router as feed_router
from app.health.router import router as health_records_router
from app.home.router import router as home_router
from app.pets.router import router as pets_router
from app.schedules.router import router as schedules_router
from app.stats.router import router as stats_router
from app.worker import Worker

configure_logging(get_settings().log_level)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    worker = (
        Worker(settings.job_workers) if settings.database_url and settings.job_workers else None
    )
    if worker:
        worker.start()
    yield
    if worker:
        worker.stop()


app = FastAPI(title="TeamHelper API", lifespan=lifespan)
app.add_middleware(RequestLogMiddleware)
register_error_handlers(app)
use_crumbie_openapi(app)


@app.get("/")
def read_root() -> dict[str, str]:
    return {"message": "Hello World"}


app.include_router(health_router)
app.include_router(auth_router)
app.include_router(me_router)
app.include_router(pets_router)
app.include_router(home_router)
app.include_router(chat_router)
app.include_router(activities_router)
app.include_router(feed_router)
app.include_router(health_records_router)
app.include_router(schedules_router)
app.include_router(stats_router)
