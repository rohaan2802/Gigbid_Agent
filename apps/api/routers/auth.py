from fastapi import APIRouter

from apps.api.auth import CurrentUser, login, register_user
from apps.api.schemas.models import LoginRequest, RegisterRequest, TokenResponse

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


@router.get("/me")
async def me(user=CurrentUser):
    """Prefer UI-shaped profile so reload session restore stays logged-in."""
    from apps.api.routers.ui_bridge import _user_profile

    return _user_profile(user)
