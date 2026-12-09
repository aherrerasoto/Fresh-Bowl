import uuid
from contextlib import asynccontextmanager

import httpx
import jwt
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

from fb_common.observability import (
    REQUEST_ID_HEADER,
    RequestIdMiddleware,
    current_request_id,
)
from fb_common.service_auth import (
    SERVICE_KEY_HEADER,
    SERVICE_NAME_HEADER,
    USER_ID_HEADER,
    USER_ROLE_HEADER,
)

from gateway_service.config import settings
from gateway_service.policies import (
    ACCESS_POLICIES,
    get_required_roles,
    resolve_service,
)

# Cabeceras del cliente que sí se reenvían. Todo lo demás se descarta;
# en particular Cookie, Authorization y cualquier X-User-* / X-Service-*.
FORWARDED_REQUEST_HEADERS = {
    "content-type",
    "accept",
    "accept-language",
    "user-agent",
    "idempotency-key",
}

# Cabeceras de la respuesta que no deben copiarse tal cual
EXCLUDED_RESPONSE_HEADERS = {
    "content-length",
    "content-encoding",
    "transfer-encoding",
    "connection",
    "keep-alive",
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    client = getattr(app.state, "http_client", None)
    if client is not None:
        await client.aclose()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Punto de entrada único: valida sesión, aplica políticas y reenvía",
    lifespan=lifespan,
)

app.add_middleware(RequestIdMiddleware, service_name="gateway")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "Idempotency-Key", "X-Request-Id"],
    expose_headers=["X-Request-Id", "Idempotent-Replay"],
)


def get_http_client(request: Request) -> httpx.AsyncClient:
    client = getattr(request.app.state, "http_client", None)

    if client is None:
        client = httpx.AsyncClient(timeout=settings.UPSTREAM_TIMEOUT)
        request.app.state.http_client = client

    return client


def identify(request: Request):
    """Valida el JWT de la cookie. Devuelve ((user_id, role), None) o (None, mensaje)."""
    token = request.cookies.get("access_token")

    if not token:
        return None, "Debe iniciar sesión"

    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        role = payload.get("role")
        user_id = int(payload["sub"])

        if not role:
            raise ValueError("El token no contiene rol")

        return (user_id, role), None

    except (jwt.InvalidTokenError, ValueError, KeyError):
        return None, "Sesión inválida o expirada"


@app.get("/health")
def health():
    return {"status": "healthy", "service": "gateway"}


@app.get("/api/v1/gateway/status")
def gateway_status():
    return {
        "gateway": settings.APP_NAME,
        "status": "active",
        "policy_count": len(ACCESS_POLICIES),
        "services": sorted(settings.SERVICE_URLS.keys()),
    }


@app.get("/api/v1/gateway/policies")
def gateway_policies(request: Request):
    identity, error = identify(request)

    if identity is None:
        return JSONResponse(status_code=401, content={"detail": error})

    if identity[1] != "administrador":
        return JSONResponse(
            status_code=403,
            content={"detail": "No tiene permisos para acceder a este recurso"},
        )

    return {"policies": ACCESS_POLICIES, "routes": settings.ROUTES}


@app.api_route("/api/v1/{full_path:path}", methods=["GET", "POST", "PATCH", "DELETE"])
async def proxy(full_path: str, request: Request):
    path = request.url.path
    method = request.method.upper()

    # Evita que una ruta "../" apunte a otro recurso que el evaluado por la política
    if ".." in path.split("/") or "//" in path:
        return JSONResponse(status_code=400, content={"detail": "Ruta no válida"})

    service = resolve_service(path)

    if service is None:
        return JSONResponse(status_code=404, content={"detail": "Ruta no encontrada"})

    required_roles = get_required_roles(path, method)

    # Sin política explícita: denegar por defecto
    if required_roles is None:
        return JSONResponse(
            status_code=403,
            content={"detail": "Operación no permitida por el Gateway"},
        )

    identity, error = identify(request)

    if required_roles:  # ruta protegida
        if identity is None:
            return JSONResponse(status_code=401, content={"detail": error})

        if identity[1] not in required_roles:
            return JSONResponse(
                status_code=403,
                content={"detail": "No tiene permisos para acceder a este recurso"},
            )

    # --- Construcción de la solicitud hacia el servicio
    headers = {
        name: value
        for name, value in request.headers.items()
        if name.lower() in FORWARDED_REQUEST_HEADERS
    }

    headers[SERVICE_NAME_HEADER] = "gateway"
    headers[SERVICE_KEY_HEADER] = settings.OUTBOUND_KEYS[service]
    headers[REQUEST_ID_HEADER] = current_request_id() or uuid.uuid4().hex

    if request.client:
        headers["X-Forwarded-For"] = request.client.host

    # Identidad ya validada: es lo único que los servicios reciben del usuario
    if identity is not None:
        headers[USER_ID_HEADER] = str(identity[0])
        headers[USER_ROLE_HEADER] = identity[1]

    url = settings.SERVICE_URLS[service] + path

    if request.url.query:
        url += "?" + request.url.query

    body = await request.body()
    client = get_http_client(request)

    try:
        upstream = await client.request(method, url, content=body, headers=headers)

    except httpx.TimeoutException:
        return JSONResponse(
            status_code=504,
            content={"detail": f"El servicio '{service}' tardó demasiado en responder"},
        )

    except httpx.HTTPError:
        return JSONResponse(
            status_code=502,
            content={"detail": f"El servicio '{service}' no está disponible"},
        )

    response = Response(content=upstream.content, status_code=upstream.status_code)

    for name, value in upstream.headers.multi_items():
        if name.lower() not in EXCLUDED_RESPONSE_HEADERS:
            response.headers.append(name, value)

    return response
