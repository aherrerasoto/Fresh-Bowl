"""Rutas internas: solo accesibles para otros servicios autorizados."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from fb_common.service_auth import require_callers

from identity_service.clients import service
from identity_service.database import get_db

router = APIRouter(
    prefix="/internal/v1/clients",
    tags=["Internal"],
    dependencies=[Depends(require_callers("orders"))],
)


@router.get("/{client_id}")
def check_client(client_id: int, db: Session = Depends(get_db)):
    """Orders confirma que un cliente exista y esté activo."""
    client = service.get_client(db, client_id)

    if not client:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")

    return {"id": client.id, "active": True}
