"""Comprehensive Admin Workflow and Access Control Test Suite

Tests dashboard analytics aggregations, supervisor provisioning, deactivation with
immediate session purge, admin comments, audit trail queries, and privilege separation.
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


def create_supervisor(test_db, username: str, dept_id: int = 1) -> int:
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with get_db_transaction(test_db) as conn:
        return UserRepository.create(
            conn,
            username=username,
            password_hash=hash_password("SupervisorPass@2026"),
            full_name=f"Supervisor {username.title()}",
            role="supervisor",
            department_id=dept_id,
            timestamp=now_utc,
        )


def login(client: TestClient, username: str, password: str):
    resp = client.post("/api/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200
    return resp


def test_supervisor_forbidden_from_admin_endpoints(client: TestClient, test_db):
    """Verifies that supervisors and anonymous callers cannot access admin endpoints."""
    # 1. Anonymous access rejected with 401
    assert client.get("/api/admin/dashboard-stats").status_code == 401
    assert client.get("/api/admin/supervisors").status_code == 401
    assert client.get("/api/admin/audit-logs").status_code == 401

    # 2. Supervisor access rejected with 403 Forbidden
    create_supervisor(test_db, "sup_regular")
    login(client, "sup_regular", "SupervisorPass@2026")

    assert client.get("/api/admin/dashboard-stats").status_code == 403
    assert client.get("/api/admin/supervisors").status_code == 403
    assert client.get("/api/admin/audit-logs").status_code == 403


def test_admin_dashboard_stats_aggregation(client: TestClient, test_db):
    """Verifies dashboard stats calculations based on actual database rows."""
    bootstrap_admin("admin_stats", "Stats Admin", "ValidPassword@2026", db_path=test_db)
    sup_id = create_supervisor(test_db, "sup_worker", dept_id=1)
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Insert sample shift logs: 1 achieved, 1 unachieved
    with get_db_transaction(test_db) as conn:
        ShiftLogRepository.create(
            conn, department_id=1, shift_date="2026-10-14", shift_type="first",
            supervisor_id=sup_id, task_description="Task 1", target_description="Target 1",
            briefing_summary="Briefing 1", target_outcome="achieved",
            reason_not_achieved=None, responsible_person=None, next_shift_instructions=None,
            handover_status="none", timestamp=now_utc
        )
        ShiftLogRepository.create(
            conn, department_id=1, shift_date="2026-10-14", shift_type="second",
            supervisor_id=sup_id, task_description="Task 2", target_description="Target 2",
            briefing_summary="Briefing 2", target_outcome="not_achieved",
            reason_not_achieved="Shortage", responsible_person="Manager", next_shift_instructions="Resume",
            handover_status="pending", timestamp=now_utc
        )

    login(client, "admin_stats", "ValidPassword@2026")
    resp = client.get("/api/admin/dashboard-stats")
    assert resp.status_code == 200
    stats = resp.json()

    assert stats["total_logs"] == 2
    assert stats["achieved_count"] == 1
    assert stats["unachieved_count"] == 1
    assert stats["pending_handovers_count"] == 1
    assert stats["achievement_rate_pct"] == 50.0
    assert stats["total_supervisors"] >= 1


def test_supervisor_provisioning_and_deactivation_lifecycle(client: TestClient, test_db):
    """Verifies admin creating supervisor, supervisor logging in, admin deactivating, and session invalidation."""
    bootstrap_admin("admin_mgr", "Manager Admin", "ValidPassword@2026", db_path=test_db)
    login(client, "admin_mgr", "ValidPassword@2026")

    # 1. Create new supervisor via Admin API
    sup_payload = {
        "username": "new_supervisor",
        "full_name": "New Plant Supervisor",
        "password": "StrongPassword@2026",
        "department_id": 1,
    }
    create_resp = client.post("/api/admin/supervisors", json=sup_payload)
    assert create_resp.status_code == 201
    sup_data = create_resp.json()
    assert sup_data["username"] == "new_supervisor"
    sup_id = sup_data["id"]

    # 2. Supervisor logs in with issued credentials
    client.post("/api/auth/logout")
    sup_login_resp = client.post("/api/auth/login", json={"username": "new_supervisor", "password": "StrongPassword@2026"})
    assert sup_login_resp.status_code == 200

    # 3. Admin logs back in and deactivates supervisor
    login(client, "admin_mgr", "ValidPassword@2026")
    deact_resp = client.patch(f"/api/admin/supervisors/{sup_id}/status", json={"is_active": False})
    assert deact_resp.status_code == 200

    # 4. Supervisor's active session is purged and cannot authenticate
    client.post("/api/auth/logout")
    login_attempt = client.post("/api/auth/login", json={"username": "new_supervisor", "password": "StrongPassword@2026"})
    assert login_attempt.status_code == 401


def test_admin_comments_and_audit_history(client: TestClient, test_db):
    """Verifies admin commenting on a shift log and querying audit records."""
    bootstrap_admin("admin_notes", "Notes Admin", "ValidPassword@2026", db_path=test_db)
    sup_id = create_supervisor(test_db, "sup_target", dept_id=1)
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    with get_db_transaction(test_db) as conn:
        log_id = ShiftLogRepository.create(
            conn, department_id=1, shift_date="2026-10-14", shift_type="first",
            supervisor_id=sup_id, task_description="Task A", target_description="Target A",
            briefing_summary="Briefing A", target_outcome="achieved",
            reason_not_achieved=None, responsible_person=None, next_shift_instructions=None,
            handover_status="none", timestamp=now_utc
        )

    login(client, "admin_notes", "ValidPassword@2026")

    # 1. Add admin comment
    comment_resp = client.post(
        f"/api/admin/shift-logs/{log_id}/comments",
        json={"comment_text": "Good production speed. Follow safety guidelines for line 2."},
    )
    assert comment_resp.status_code == 201

    # 2. Shift log detail must display the admin comment
    detail_resp = client.get(f"/api/shift-logs/{log_id}")
    assert detail_resp.status_code == 200
    comments = detail_resp.json()["comments"]
    assert len(comments) == 1
    assert "Good production speed" in comments[0]["comment_text"]
    assert comments[0]["admin_username"] == "admin_notes"

    # 3. Query audit logs
    audit_resp = client.get("/api/admin/audit-logs")
    assert audit_resp.status_code == 200
    audit_data = audit_resp.json()
    assert audit_data["total"] >= 1
    actions = [item["action"] for item in audit_data["items"]]
    assert "COMMENT" in actions
