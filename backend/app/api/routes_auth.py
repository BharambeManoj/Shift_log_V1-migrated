"""Authentication Endpoints Router

Implements login, logout, and current user profile endpoints using stateless JWTs inside HttpOnly cookies.
"""
from fastapi import APIRouter, Request, Response, Depends
from ..config import settings
from ..schemas.auth import (
    LoginRequest,
    UserProfileResponse,
    AuthSuccessResponse,
    LogoutResponse,
)
from ..services.auth_service import AuthService
from .deps import get_current_user, get_client_ip

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/login", response_model=AuthSuccessResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response
):
    """Authenticates user credentials and issues a stateless JWT inside a secure HttpOnly session cookie."""
    client_ip = get_client_ip(request)
    user_agent = request.headers.get("User-Agent")

    jwt_token, user_profile = AuthService.authenticate_and_create_session(
        username=payload.username,
        password=payload.password,
        ip_address=client_ip,
        user_agent=user_agent,
    )

    # Issue secure HttpOnly session cookie containing the signed JWT
    # Omitting 'max_age' and 'expires' converts this cookie into a browser session cookie,
    # forcing deletion as soon as the browser application is closed.
    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=jwt_token,
        httponly=True,
        secure=settings.SESSION_SECURE_COOKIE,
        samesite=settings.SESSION_SAME_SITE,
        path=settings.SESSION_COOKIE_PATH,
    )

    return AuthSuccessResponse(
        success=True,
        user=UserProfileResponse(**user_profile),
        message="Authentication successful",
    )


@router.post("/logout", response_model=LogoutResponse)
async def logout(
    request: Request,
    response: Response,
    current_user: dict = Depends(get_current_user)
):
    """Records logout audit event and clears the JWT session cookie."""
    token = request.cookies.get(settings.SESSION_COOKIE_NAME) or ""
    client_ip = get_client_ip(request)

    AuthService.terminate_session(token, current_user, ip_address=client_ip)

    response.delete_cookie(
        key=settings.SESSION_COOKIE_NAME,
        path=settings.SESSION_COOKIE_PATH,
        httponly=True,
        samesite=settings.SESSION_SAME_SITE,
    )

    return LogoutResponse(
        success=True,
        message="Logged out successfully",
    )


@router.get("/me", response_model=UserProfileResponse)
async def get_my_profile(
    current_user: dict = Depends(get_current_user)
):
    """Returns the authenticated user's profile and permissions."""
    return UserProfileResponse(**current_user)
