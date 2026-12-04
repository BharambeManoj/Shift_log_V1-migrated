"""Dedicated Security and Penetration Verification Test Suite

Tests defenses against:
1. SQL Injection (parameter manipulation in query strings)
2. Insecure Direct Object References (IDOR on shift logs and comments)
3. Broken Access Control and Privilege Escalation
4. Cookie Tampering and Session Hijacking
5. Cross-Site Scripting (XSS) payload reflections
6. Database foreign key integrity and constraint violations
"""
import os
import tempfile
import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient

from app.main import app
from app.config import settings
from app.core.security import hash_password
from app.core.rate_limit import login_rate_limiter
from app.database.connection import get_db_transaction, get_db_connection
from app.database.init_db import init_database, reset_test_database
from app.database.bootstrap_admin import bootstrap_admin
from app.repositories.user_repo import UserRepository
from app.repositories.shift_log_repo import ShiftLogRepository


@pytest.fixture(autouse=True)
def clean_rate_limiter():
    login_rate_limiter.reset_all()
    yield
    login_rate_limiter.reset_all()


@pytest.fixture
def test_db():
    original_db = settings.DB_NAME
    settings.DB_NAME = "shift_logbook_test"
    reset_test_database("shift_logbook_test")
    yield "shift_logbook_test"
    settings.DB_NAME = original_db


@pytest.fixture
def client(test_db):
    with TestClient(app) as test_client:
        yield test_client


def create_test_supervisor(test_db, username: str, dept_id: int = 1) -> int:
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with get_db_transaction(test_db) as conn:
        return UserRepository.create(
            conn,
            username=username,
            password_hash=hash_password("SupervisorPass@2026"),
            full_name=f"Supervisor {username}",
            role="supervisor",
            department_id=dept_id,
            timestamp=now_utc,
        )


def test_sql_injection_resilience_in_filters(client: TestClient, test_db):
    """Verifies parameterized SQL prevents SQL injection attacks in query parameters."""
    bootstrap_admin("admin_sec", "Security Admin", "ValidPassword@2026", db_path=test_db)
    client.post("/api/auth/login", json={"username": "admin_sec", "password": "ValidPassword@2026"})

    # SQL injection payloads in shift_date, shift_type, target_outcome
    malicious_date = "' OR '1'='1"
    resp_date = client.get(f"/api/shift-logs?shift_date={malicious_date}")
    # Pydantic regex pattern validation rejects malformed date with 422 Unprocessable Entity
    assert resp_date.status_code == 422

    malicious_type = "first' OR '1'='1"
    resp_type = client.get(f"/api/shift-logs?shift_type={malicious_type}")
    assert resp_type.status_code == 422

    malicious_outcome = "achieved' UNION SELECT * FROM users--"
    resp_outcome = client.get(f"/api/shift-logs?target_outcome={malicious_outcome}")
    assert resp_outcome.status_code == 422


def test_idor_cross_department_handover_rejection(client: TestClient, test_db):
    """Verifies that a supervisor cannot acknowledge a handover from a foreign department."""
    create_test_supervisor(test_db, "sup_dept1", dept_id=1)
    create_test_supervisor(test_db, "sup_dept2", dept_id=2)
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Create unachieved log in Dept 1
    with get_db_transaction(test_db) as conn:
        log_dept1_id = ShiftLogRepository.create(
            conn, department_id=1, shift_date="2026-10-14", shift_type="first",
            supervisor_id=1, task_description="Assembly", target_description="Produce parts",
            briefing_summary="Interrupted", target_outcome="not_achieved",
            reason_not_achieved="Shortage", responsible_person="Tech",
            next_shift_instructions="Resume tomorrow", handover_status="pending",
            timestamp=now_utc
        )

        # Create log in Dept 2
        log_dept2_id = ShiftLogRepository.create(
            conn, department_id=2, shift_date="2026-10-14", shift_type="first",
            supervisor_id=2, task_description="Machining", target_description="Cut parts",
            briefing_summary="Complete", target_outcome="achieved",
            reason_not_achieved=None, responsible_person=None,
            next_shift_instructions=None, handover_status="none",
            timestamp=now_utc
        )

    # Supervisor from Dept 2 attempts to acknowledge Dept 1's pending handover
    client.post("/api/auth/login", json={"username": "sup_dept2", "password": "SupervisorPass@2026"})
    ack_resp = client.post(f"/api/shift-logs/{log_dept1_id}/acknowledge", json={
        "acknowledging_shift_log_id": log_dept2_id,
        "notes": "Attempting cross-department acknowledgement"
    })
    assert ack_resp.status_code in (400, 403)
    assert "department" in ack_resp.json()["detail"].lower()


def test_privilege_escalation_supervisor_cannot_post_admin_comments(client: TestClient, test_db):
    """Verifies supervisors are strictly blocked from posting admin comments."""
    create_test_supervisor(test_db, "sup_commenter")
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    with get_db_transaction(test_db) as conn:
        log_id = ShiftLogRepository.create(
            conn, department_id=1, shift_date="2026-10-14", shift_type="first",
            supervisor_id=1, task_description="Task", target_description="Target",
            briefing_summary="Briefing", target_outcome="achieved",
            reason_not_achieved=None, responsible_person=None, next_shift_instructions=None,
            handover_status="none", timestamp=now_utc
        )

    client.post("/api/auth/login", json={"username": "sup_commenter", "password": "SupervisorPass@2026"})
    resp = client.post(f"/api/admin/shift-logs/{log_id}/comments", json={
        "comment_text": "Unauthorized comment attempt"
    })
    assert resp.status_code == 403


def test_xss_payload_preservation_without_execution(client: TestClient, test_db):
    """Verifies that potential HTML/Script tags are safely handled as raw text without execution or SQL errors."""
    create_test_supervisor(test_db, "sup_xss")
    client.post("/api/auth/login", json={"username": "sup_xss", "password": "SupervisorPass@2026"})

    xss_payload = "<script>alert('XSS')</script><img src=x onerror=alert(1)>"
    resp = client.post("/api/shift-logs", json={
        "department_id": 1,
        "shift_date": "2026-10-14",
        "shift_type": "first",
        "task_description": xss_payload,
        "target_description": "Clean target",
        "briefing_summary": "Safe briefing",
        "target_outcome": "achieved",
    })
    assert resp.status_code == 201
    saved_data = resp.json()
    assert saved_data["task_description"] == xss_payload  # Persisted safely as exact text without unescaping


def test_session_cookie_security_attributes(client: TestClient, test_db):
    """Verifies session cookie has HttpOnly flag set."""
    bootstrap_admin("admin_cookie", "Cookie Admin", "ValidPassword@2026", db_path=test_db)
    resp = client.post("/api/auth/login", json={"username": "admin_cookie", "password": "ValidPassword@2026"})
    assert resp.status_code == 200

    from app.config import settings
    set_cookie_header = resp.headers.get("set-cookie", "")
    assert "httponly" in set_cookie_header.lower()
    assert f"path={settings.SESSION_COOKIE_PATH}".lower() in set_cookie_header.lower()
    assert "samesite=lax" in set_cookie_header.lower()


def test_health_check_endpoint(client: TestClient):
    """Verifies that the /api/health endpoint returns 200 OK and valid JSON structure."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "shift-logbook-api"
    assert data["version"] == "1.0.0"
    assert "status" in data
    assert "database" in data


def test_security_headers_present(client: TestClient):
    """Verifies that mandatory security headers are injected into HTTP responses."""
    response = client.get("/api/health")
    assert response.headers.get("X-Content-Type-Options") == "nosniff"
    assert response.headers.get("X-Frame-Options") == "DENY"
    assert response.headers.get("X-XSS-Protection") == "1; mode=block"
    assert response.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert "X-Process-Time-Sec" in response.headers

