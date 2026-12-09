from fastapi import FastAPI

from fb_common.http_client import register_error_handlers
from fb_common.observability import RequestIdMiddleware
from fb_common.service_auth import ServiceAuthMiddleware

from payments_service.config import settings
from payments_service.database import Base, engine
from payments_service import models  # noqa: F401
from payments_service.routes import router as payments_router

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Microservicio de pagos (proveedor simulado)",
)

Base.metadata.create_all(bind=engine)

app.add_middleware(ServiceAuthMiddleware, caller_keys=settings.CALLER_KEYS)
app.add_middleware(RequestIdMiddleware, service_name="payments")
register_error_handlers(app)

app.include_router(payments_router, prefix="/api/v1")


@app.get("/health")
def health():
    return {"status": "healthy", "service": "payments"}
