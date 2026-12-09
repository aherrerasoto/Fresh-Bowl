from fastapi import FastAPI

from fb_common.http_client import register_error_handlers
from fb_common.observability import RequestIdMiddleware
from fb_common.service_auth import ServiceAuthMiddleware

from clients_service.config import settings
from clients_service.database import Base, engine
from clients_service import models  # noqa: F401
from clients_service.routes import router as clients_router
from clients_service.internal_routes import router as internal_router

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Microservicio de clientes: fichas de contacto administradas por el personal",
)

Base.metadata.create_all(bind=engine)

app.add_middleware(ServiceAuthMiddleware, caller_keys=settings.CALLER_KEYS)
app.add_middleware(RequestIdMiddleware, service_name="clients")
register_error_handlers(app)

app.include_router(clients_router, prefix="/api/v1")
app.include_router(internal_router)


@app.get("/health")
def health():
    return {"status": "healthy", "service": "clients"}
