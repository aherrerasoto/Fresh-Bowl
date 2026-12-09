from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from fb_common.service_auth import Principal, require_authenticated

from identity_service.auth import service
from identity_service.auth.models import User
from identity_service.auth.schemas import UserLogin, UserRegister, UserResponse
from identity_service.config import settings
from identity_service.database import get_db
from identity_service.security import create_access_token

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=201)
def register(data: UserRegister, db: Session = Depends(get_db)):
    user = service.register_user(db, data)

    if not user:
        raise HTTPException(
            status_code=409,
            detail="Ya existe una cuenta con ese correo",
        )

    return user


@router.post("/login")
def login(data: UserLogin, response: Response, db: Session = Depends(get_db)):
    user = service.authenticate_user(db, data.email, data.password)

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Correo o contraseña incorrectos",
        )

    token = create_access_token(user.id, user.role)

    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="lax",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )

    return {
        "message": "Inicio de sesión exitoso",
        "user": {
            "id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role,
        },
    }


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(
        key="access_token",
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="lax",
        path="/",
    )

    return {"message": "Sesión cerrada correctamente"}


@router.get("/me", response_model=UserResponse)
def get_my_profile(
    principal: Principal = Depends(require_authenticated()),
    db: Session = Depends(get_db),
):
    # El Gateway validó el JWT; aquí se confirma que el usuario siga activo.
    user = (
        db.query(User)
        .filter(User.id == principal.user_id, User.active == True)
        .first()
    )

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Usuario no encontrado o inactivo",
        )

    return user
