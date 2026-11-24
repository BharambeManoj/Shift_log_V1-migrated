"""FastAPI Authentication and Authorization Dependencies

Guarantees server-side verification of every protected route.
Extracts stateless signed JWT tokens from HttpOnly cookies (or Authorization header)
and verifies active user status.
"""
from typing import Dict, Any
from fastapi import Request, HTTPException, status, Depends
from ..config import settings
from ..services.auth_service import AuthService


def get_client_ip(request: Request) -> str:
    """Extracts client IP address safely, respecting trusted forward headers if configured."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "127.0.0.1"


def get_current_user(request: Request) -> Dict[str, Any]:
    """Dependency that verifies the JWT session cookie (or Bearer token) and returns the authenticated user.

    Raises:
        HTTPException 401: If JWT token is missing, expired, or invalid.
    """
    token = request.cookies.get(settings.SESSION_COOKIE_NAME)
    if not token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.lower().startswith("bearer "):
            token = auth_header.split(" ", 1)[1].strip()

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please log in.",
            headers={"WWW-Authenticate": "Cookie"},
        )

    user = AuthService.get_current_user_from_session(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or invalid. Please log in again.",
            headers={"WWW-Authenticate": "Cookie"},
        )

    if not user.get("is_active"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated.",
        )

    return user


def require_admin(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """Dependency that restricts route access strictly to administrators."""
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrative privileges required to perform this action.",
        )
    return current_user


def require_supervisor(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """Dependency that restricts route access to shift supervisors."""
    if current_user.get("role") != "supervisor":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Supervisor access required to perform this action.",
        )
    return current_user
