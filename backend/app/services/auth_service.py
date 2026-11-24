"""Authentication Domain Service

Coordinates password verification, rate-limiting, stateless JWT creation,
and audit trail generation without storing session rows in SQLite.
"""
from datetime import datetime, timezone
from typing import Optional, Tuple, Dict, Any
from fastapi import HTTPException, status

from ..config import settings
from ..core.security import verify_password, create_jwt_token, decode_jwt_token
from ..core.rate_limit import login_rate_limiter
from ..database.connection import get_db_connection, get_db_transaction
from ..repositories.user_repo import UserRepository
from ..repositories.audit_repo import AuditRepository


class AuthService:
    @staticmethod
    def authenticate_and_create_session(
        username: str,
        password: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        db_path: Optional[str] = None
    ) -> Tuple[str, Dict[str, Any]]:
        """Validates credentials and issues a stateless signed JWT token.

        Raises:
            HTTPException 429: If rate limit exceeded.
            HTTPException 401: If credentials invalid or account disabled.
        """
        ip = ip_address or "127.0.0.1"
        clean_user = username.strip().lower()

        # 1. Rate Limiting Check
        is_limited, retry_after = login_rate_limiter.is_rate_limited(ip, clean_user)
        if is_limited:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Too many failed login attempts. Please try again in {retry_after} seconds.",
                headers={"Retry-After": str(retry_after)},
            )

        now = datetime.now(timezone.utc)
        now_utc = now.strftime("%Y-%m-%dT%H:%M:%SZ")

        # 2. User Lookup
        with get_db_connection(db_path) as conn:
            user = UserRepository.get_by_username(conn, clean_user)

        # Constant-time mitigation: if user does not exist or disabled, record failure and fail
        if not user or not user["is_active"]:
            login_rate_limiter.record_failure(ip, clean_user)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password.",
            )

        # 3. Password Verification
        if not verify_password(password, user["password_hash"]):
            login_rate_limiter.record_failure(ip, clean_user)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password.",
            )

        # 4. Success: Clear rate limit failure counters
        login_rate_limiter.clear(ip, clean_user)

        # 5. Create Stateless Signed JWT Token (Zero database rows in sessions)
        jwt_token = create_jwt_token(
            payload={
                "sub": user["id"],
                "username": user["username"],
                "role": user["role"],
            },
            expires_in_seconds=getattr(settings, "SESSION_MAX_AGE_SECONDS", 43200),
        )

        with get_db_transaction(db_path) as conn:
            # Audit event
            AuditRepository.log(
                conn,
                entity_type="auth",
                entity_id=user["id"],
                action="LOGIN",
                actor_user_id=user["id"],
                actor_username=user["username"],
                ip_address=ip,
                previous_state=None,
                new_state={"action": "login_successful", "role": user["role"], "auth_mode": "jwt"},
                timestamp=now_utc,
            )

        user_dict = {
            "id": user["id"],
            "username": user["username"],
            "full_name": user["full_name"],
            "role": user["role"],
            "department_id": user["department_id"],
            "department_name": user["department_name"],
            "department_code": user["department_code"],
            "main_department_id": user.get("main_department_id"),
            "main_department_name": user.get("main_department_name"),
            "is_active": bool(user["is_active"]),
        }
        return jwt_token, user_dict

    @staticmethod
    def terminate_session(
        session_id: str,
        user: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None
    ) -> None:
        """Records logout in the audit trail (JWT cookie is cleared by the response)."""
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with get_db_transaction(db_path) as conn:
            AuditRepository.log(
                conn,
                entity_type="auth",
                entity_id=user["id"],
                action="LOGOUT",
                actor_user_id=user["id"],
                actor_username=user["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state=None,
                new_state={"action": "logout_successful"},
                timestamp=now_utc,
            )

    @staticmethod
    def get_current_user_from_session(
        token: str,
        db_path: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Verifies the stateless JWT token and returns the active user profile."""
        claims = decode_jwt_token(token)
        if not claims:
            return None

        user_id = claims.get("sub")
        if not user_id:
            return None

        with get_db_connection(db_path) as conn:
            row = UserRepository.get_by_id(conn, int(user_id))
            if not row or not row["is_active"]:
                return None
            return {
                "id": row["id"],
                "username": row["username"],
                "full_name": row["full_name"],
                "role": row["role"],
                "department_id": row["department_id"],
                "department_name": row["department_name"],
                "department_code": row["department_code"],
                "main_department_id": row.get("main_department_id"),
                "main_department_name": row.get("main_department_name"),
                "is_active": bool(row["is_active"]),
            }
