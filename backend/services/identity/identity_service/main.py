from fastapi import FastAPI

from fb_common.http_client import register_error_handlers
from fb_common.service_auth import ServiceAuthMiddleware

from identity_service.config import settings
from identity_service.database import Base, engine

# Los modelos deben importarse antes de create_all
from identity_service.auth import models as auth_models  # noqa: F401
from identity_service.clients import models as client_models  # noqa: F401

from identity_service.auth.routes import router as auth_router
from identity_service.clients.routes import router as clients_router
from identity_service.clients.internal_routes import router as internal_clients_router

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Microservicio de identidad: autenticación y clientes",
)

Base.metadata.create_all(bind=engine)

app.add_middleware(ServiceAuthMiddleware, caller_keys=settings.CALLER_KEYS)
register_error_handlers(app)

app.include_router(auth_router, prefix="/api/v1")
app.include_router(clients_router, prefix="/api/v1")
app.include_router(internal_clients_router)


@app.get("/health")
def health():
    return {"status": "healthy", "service": "identity"}
