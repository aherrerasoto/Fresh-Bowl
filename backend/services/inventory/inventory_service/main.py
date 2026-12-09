from fastapi import FastAPI

from fb_common.http_client import register_error_handlers
from fb_common.observability import RequestIdMiddleware
from fb_common.service_auth import ServiceAuthMiddleware

from inventory_service.config import settings
from inventory_service.database import Base, SessionLocal, engine
from inventory_service import models  # noqa: F401
from inventory_service.routes import router as ingredients_router
from inventory_service.internal_routes import router as internal_router
from inventory_service.seed import seed_ingredients

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Microservicio de inventario: ingredientes, precios y existencias",
)

Base.metadata.create_all(bind=engine)

if settings.SEED_ON_START:
    with SessionLocal() as _db:
        seed_ingredients(_db, settings.DEFAULT_SEED_STOCK)

app.add_middleware(ServiceAuthMiddleware, caller_keys=settings.CALLER_KEYS)
app.add_middleware(RequestIdMiddleware, service_name="inventory")
register_error_handlers(app)

app.include_router(ingredients_router, prefix="/api/v1")
app.include_router(internal_router)


@app.get("/health")
def health():
    return {"status": "healthy", "service": "inventory"}
