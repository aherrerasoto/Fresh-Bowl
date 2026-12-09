from fastapi import FastAPI

from fb_common.http_client import register_error_handlers
from fb_common.observability import RequestIdMiddleware
from fb_common.service_auth import ServiceAuthMiddleware

from auth_service.config import settings
from auth_service.database import Base, engine

# Los modelos deben importarse antes de create_all
from auth_service.auth import models as auth_models  # noqa: F401

from auth_service.auth.routes import router as auth_router

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Microservicio de autenticación: registro, login, sesión y usuarios",
)

Base.metadata.create_all(bind=engine)

app.add_middleware(ServiceAuthMiddleware, caller_keys=settings.CALLER_KEYS)
app.add_middleware(RequestIdMiddleware, service_name="auth")
register_error_handlers(app)

app.include_router(auth_router, prefix="/api/v1")


@app.get("/health")
def health():
    return {"status": "healthy", "service": "auth"}
