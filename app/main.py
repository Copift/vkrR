from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from app.core.config import settings
from app.db.preflight import validate_required_schema
from app.db.session import SessionLocal
from app.modules.events.moderation_worker import start_moderation_worker, stop_moderation_worker
from app.modules.venues import service as venues_service
from app.modules.users.routes import router as users_router
from app.modules.venues.routes import router as venues_router
from app.modules.events.routes import router as events_router

app = FastAPI(title="dipl API")

uploads_root = Path(settings.UPLOADS_ROOT)
uploads_root.mkdir(parents=True, exist_ok=True)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users_router, prefix="/api/users", tags=["users"])
app.include_router(venues_router, prefix="/api/venues", tags=["venues"])
app.include_router(events_router, prefix="/api/events", tags=["events"])
app.mount("/uploads", StaticFiles(directory=str(uploads_root)), name="uploads")


@app.on_event("startup")
def startup_checks() -> None:
    if settings.STRICT_SCHEMA_CHECK:
        validate_required_schema()
    db = SessionLocal()
    try:
        foreign = venues_service.count_foreign_city_venues(db)
        if foreign:
            print(
                f"[startup] warning: found {foreign} venues outside PROJECT_CITY='{settings.PROJECT_CITY}'. "
                "These venues are ignored by API filters."
            )
    finally:
        db.close()
    start_moderation_worker()


@app.on_event("shutdown")
def shutdown_checks() -> None:
    stop_moderation_worker()


@app.get("/health")
def health_check():
    return {"status": "ok"}
