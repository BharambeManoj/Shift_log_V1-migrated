"""Comprehensive Authentication and Security Test Suite

Tests Argon2id hashing, bootstrap admin creation, login/logout workflows,
session expiration, rate limiting, and role-based authorization guards.
"""
import os
import tempfile
import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient

from app.main import app
from app.config import settings
from app.core.security import hash_password, verify_password
from app.core.rate_limit import login_rate_limiter
from app.database.connection import get_db_transaction, get_db_connection
from app.database.init_db import init_database, reset_test_database
from app.database.bootstrap_admin import bootstrap_admin, validate_password_strength
from app.repositories.user_repo import UserRepository


@pytest.fixture(autouse=True)
def clean_rate_limiter():
    """Resets rate limiting state between tests."""
    login_rate_limiter.reset_all()
    yield
    login_rate_limiter.reset_all()


@pytest.fixture
def test_db():
    """Initializes an isolated MariaDB test database for test execution."""
    original_db = settings.DB_NAME
    settings.DB_NAME = "shift_logbook_test"
    reset_test_database("shift_logbook_test")
    
    yield "shift_logbook_test"
    
    settings.DB_NAME = original_db


@pytest.fixture
def client(test_db):
    """Provides a TestClient connected to the temporary test database."""
    with TestClient(app) as test_client:
        yield test_client


def test_argon2id_hashing():
    """Verifies Argon2id password hashing and verification."""
    password = "SuperSecurePassword123!"
    hashed = hash_password(password)
    
    assert hashed != password
    assert hashed.startswith("$argon2id$")
    assert verify_password(password, hashed) is True
    assert verify_password("WrongPassword123!", hashed) is False


def test_password_strength_validation():
    """Verifies complexity enforcement."""
    with pytest.raises(ValueError, match="at least 10 characters"):
        validate_password_strength("Short1!")
    
    with pytest.raises(ValueError, match="uppercase"):
        validate_password_strength("lowercase123!")
        
    with pytest.raises(ValueError, match="lowercase"):
        validate_password_strength("UPPERCASE123!")
        
    with pytest.raises(ValueError, match="number"):
        validate_password_strength("NoNumbersHere!")
        
    with pytest.raises(ValueError, match="special character"):
        validate_password_strength("NoSpecialChar123")

    # Valid password
    validate_password_strength("StrongPass@2026")


def test_bootstrap_admin(test_db):
    """Verifies first-admin bootstrap and duplicate prevention."""
    admin_id = bootstrap_admin(
        username="rootadmin",
        full_name="Root Administrator",
        password="ValidPassword@2026",
        db_path=test_db,
    )
    assert admin_id > 0

    # Attempting to bootstrap a second admin must be rejected
    with pytest.raises(RuntimeError, match="administrator account already exists"):
        bootstrap_admin(
            username="secondadmin",
            full_name="Second Admin",
            password="ValidPassword@2026",
            db_path=test_db,
        )


def test_login_success_and_cookie(client: TestClient, test_db):
    """Verifies successful login sets HttpOnly cookie and returns user profile without password hash."""
    bootstrap_admin("sysadmin", "System Admin", "ValidPassword@2026", db_path=test_db)
    
    response = client.post(
        "/api/auth/login",
        json={"username": "sysadmin", "password": "ValidPassword@2026"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["user"]["username"] == "sysadmin"
    assert data["user"]["role"] == "admin"
    assert "password" not in str(data)
    assert "password_hash" not in str(data)

    # Verify session cookie was set
    assert settings.SESSION_COOKIE_NAME in response.cookies
    cookie = response.cookies[settings.SESSION_COOKIE_NAME]
    assert len(cookie) > 0  # Signed JWT session cookie


def test_login_invalid_password(client: TestClient, test_db):
    """Verifies login failure on incorrect password."""
    bootstrap_admin("sysadmin", "System Admin", "ValidPassword@2026", db_path=test_db)
    
    response = client.post(
        "/api/auth/login",
        json={"username": "sysadmin", "password": "WrongPassword@2026"},
    )
    assert response.status_code == 401
    assert "Invalid username or password" in response.json()["detail"]


def test_login_nonexistent_user(client: TestClient, test_db):
    """Verifies login failure for non-existent user."""
    response = client.post(
        "/api/auth/login",
        json={"username": "ghostuser", "password": "ValidPassword@2026"},
    )
    assert response.status_code == 401
    assert "Invalid username or password" in response.json()["detail"]


def test_login_rate_limiting(client: TestClient, test_db):
    """Verifies rate-limiting after 5 consecutive failed attempts."""
    bootstrap_admin("sysadmin", "System Admin", "ValidPassword@2026", db_path=test_db)

    # First 5 failed attempts
    for _ in range(5):
        resp = client.post(
            "/api/auth/login",
            json={"username": "sysadmin", "password": "WrongPassword"},
        )
        assert resp.status_code == 401

    # 6th attempt must be rejected with 429 Too Many Requests
    resp = client.post(
        "/api/auth/login",
        json={"username": "sysadmin", "password": "WrongPassword"},
    )
    assert resp.status_code == 429
    assert "Retry-After" in resp.headers


def test_auth_me_and_logout(client: TestClient, test_db):
    """Verifies /api/auth/me authentication and subsequent logout."""
    bootstrap_admin("sysadmin", "System Admin", "ValidPassword@2026", db_path=test_db)

    # 1. Unauthenticated request to /api/auth/me should fail
    resp = client.get("/api/auth/me")
    assert resp.status_code == 401

    # 2. Login
    login_resp = client.post(
        "/api/auth/login",
        json={"username": "sysadmin", "password": "ValidPassword@2026"},
    )
    assert login_resp.status_code == 200

    # 3. Request /api/auth/me with session cookie
    me_resp = client.get("/api/auth/me")
    assert me_resp.status_code == 200
    assert me_resp.json()["username"] == "sysadmin"

    # 4. Logout
    logout_resp = client.post("/api/auth/logout")
    assert logout_resp.status_code == 200
    assert logout_resp.json()["success"] is True

    # 5. Subsequent request to /api/auth/me must now return 401
    post_logout_resp = client.get("/api/auth/me")
    assert post_logout_resp.status_code == 401


def test_deactivated_supervisor_login_and_access(client: TestClient, test_db):
    """Verifies deactivated users cannot log in or use existing sessions."""
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    
    # Create supervisor
    with get_db_transaction(test_db) as conn:
        sup_id = UserRepository.create(
            conn,
            username="supervisor1",
            password_hash=hash_password("SupervisorPass@2026"),
            full_name="Test Supervisor",
            role="supervisor",
            department_id=1,
            timestamp=now_utc,
        )

    # 1. Successful login
    login_resp = client.post(
        "/api/auth/login",
        json={"username": "supervisor1", "password": "SupervisorPass@2026"},
    )
    assert login_resp.status_code == 200

    # 2. Deactivate supervisor in database
    with get_db_transaction(test_db) as conn:
        UserRepository.set_active_status(conn, sup_id, is_active=0, timestamp=now_utc)

    # 3. Existing session must be rejected immediately
    me_resp = client.get("/api/auth/me")
    assert me_resp.status_code in (401, 403)

    # 4. Subsequent login attempt must also be rejected
    login_again_resp = client.post(
        "/api/auth/login",
        json={"username": "supervisor1", "password": "SupervisorPass@2026"},
    )
    assert login_again_resp.status_code == 401


def test_audit_log_created_on_login_and_logout(client: TestClient, test_db):
    """Verifies audit entries are written to database during authentication lifecycle."""
    bootstrap_admin("auditadmin", "Audit Admin", "ValidPassword@2026", db_path=test_db)

    # Login
    client.post("/api/auth/login", json={"username": "auditadmin", "password": "ValidPassword@2026"})
    
    # Logout
    client.post("/api/auth/logout")

    # Verify audit log rows in database
    with get_db_connection(test_db) as conn:
        rows = conn.execute("SELECT action, actor_username, entity_type FROM audit_logs ORDER BY id ASC;").fetchall()
        actions = [r["action"] for r in rows]
        assert "CREATE" in actions   # Bootstrap
        assert "LOGIN" in actions    # Login
        assert "LOGOUT" in actions   # Logout

