from fastapi import FastAPI

from fb_common.http_client import register_error_handlers
from fb_common.observability import RequestIdMiddleware
from fb_common.service_auth import ServiceAuthMiddleware

from orders_service.config import settings
from orders_service.database import Base, engine
from orders_service import models  # noqa: F401
from orders_service.routes import router as orders_router
from orders_service.internal_routes import router as internal_router

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Microservicio de pedidos",
)

Base.metadata.create_all(bind=engine)

app.add_middleware(ServiceAuthMiddleware, caller_keys=settings.CALLER_KEYS)
app.add_middleware(RequestIdMiddleware, service_name="orders")
register_error_handlers(app)

app.include_router(orders_router, prefix="/api/v1")
app.include_router(internal_router)


@app.get("/health")
def health():
    return {"status": "healthy", "service": "orders"}
