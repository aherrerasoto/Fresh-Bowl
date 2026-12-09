from fastapi import FastAPI

from fb_common.http_client import register_error_handlers
from fb_common.service_auth import ServiceAuthMiddleware

from orders_service.config import settings
from orders_service.database import Base, engine
from orders_service import models  # noqa: F401
from orders_service.routes import router as orders_router
from orders_service.internal_routes import router as internal_router

# Aplicación independiente
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Microservicio de pedidos",
)
# Persistencia propia
Base.metadata.create_all(bind=engine)

# Seguridad entre servicios
app.add_middleware(ServiceAuthMiddleware, caller_keys=settings.CALLER_KEYS)
register_error_handlers(app)

# Separación de rutas
app.include_router(orders_router, prefix="/api/v1")
app.include_router(internal_router)

# Verificación de disponibilidad
@app.get("/health")
def health():
    return {"status": "healthy", "service": "orders"}
