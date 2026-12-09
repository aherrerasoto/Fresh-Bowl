from fastapi import FastAPI

from fb_common.http_client import register_error_handlers
from fb_common.observability import RequestIdMiddleware
from fb_common.service_auth import ServiceAuthMiddleware

from graphql_service.config import settings
from graphql_service.routes import router as graphql_router

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Agrega información de Inventory y Orders mediante HTTP",
)

app.add_middleware(ServiceAuthMiddleware, caller_keys=settings.CALLER_KEYS)
app.add_middleware(RequestIdMiddleware, service_name="graphql")
register_error_handlers(app)

app.include_router(graphql_router, prefix="/api/v1")


@app.get("/health")
def health():
    return {"status": "healthy", "service": "graphql"}
