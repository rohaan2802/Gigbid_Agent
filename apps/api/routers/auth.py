from fastapi import APIRouter

from apps.api.auth import CurrentUser, login, register_user
from apps.api.schemas.models import LoginRequest, RegisterRequest, TokenResponse, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def auth_login(body: LoginRequest):
    return login(body.email, body.password)


@router.post("/register", response_model=TokenResponse)
async def auth_register(body: RegisterRequest):
    return register_user(
        body.email,
        body.password,
        display_name=body.display_name,
        persona=body.persona,
    )


@router.get("/me", response_model=UserOut)
async def me(user=CurrentUser):
    return user
