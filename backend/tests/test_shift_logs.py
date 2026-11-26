"""Comprehensive Shift Log and Handover Test Suite

Tests conditional target validation, handover continuity, IDOR prevention,
editing freeze rules, and audit trail generation.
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


def login_user(client: TestClient, username: str, password: str = "SupervisorPass@2026"):
    resp = client.post("/api/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200
    return resp


def test_list_departments(client: TestClient, test_db):
    """Verifies that authenticated users can list active departments."""
    create_supervisor(test_db, "sup_dept")
    login_user(client, "sup_dept")

    resp = client.get("/api/departments")
    assert resp.status_code == 200
    depts = resp.json()
    assert len(depts) >= 5
    codes = [d["code"] for d in depts]
    assert "ASSY_1" in codes
    assert "MACH" in codes


def test_create_shift_log_target_achieved(client: TestClient, test_db):
    """Verifies creating a shift log where target is achieved."""
    create_supervisor(test_db, "sup_achieved")
    login_user(client, "sup_achieved")

    payload = {
        "department_id": 1,
        "shift_date": "2026-10-14",
        "shift_type": "first",
        "task_description": "Standard assembly line production run.",
        "target_description": "Produce 500 completed motor housing units.",
        "briefing_summary": "Shift executed on schedule without downtime.",
        "target_outcome": "achieved",
    }

    resp = client.post("/api/shift-logs", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["target_outcome"] == "achieved"
    assert data["handover_status"] in ("none", "pending")
    assert data["supervisor_username"] == "sup_achieved"
    assert data["reason_not_achieved"] is None


def test_create_shift_log_target_not_achieved_missing_fields_rejected(client: TestClient, test_db):
    """Verifies that when target is not achieved, conditional fields are strictly enforced."""
    create_supervisor(test_db, "sup_unachieved_bad")
    login_user(client, "sup_unachieved_bad")

    # Missing reason, responsible person, instructions
    payload = {
        "department_id": 1,
        "shift_date": "2026-10-14",
        "shift_type": "second",
        "task_description": "Machining precision shaft components.",
        "target_description": "Complete 300 shafts.",
        "briefing_summary": "Machine #3 conveyor broke at 18:00.",
        "target_outcome": "not_achieved",
    }

    resp = client.post("/api/shift-logs", json=payload)
    assert resp.status_code == 422
    err_text = str(resp.json())
    assert "reason_not_achieved" in err_text
    assert "responsible_person" in err_text
    assert "next_shift_instructions" in err_text


def test_create_shift_log_target_not_achieved_success_and_pending_handover(client: TestClient, test_db):
    """Verifies that a valid unachieved log is marked pending and visible in pending handovers."""
    create_supervisor(test_db, "sup_out", dept_id=1)
    login_user(client, "sup_out")

    payload = {
        "department_id": 1,
        "shift_date": "2026-10-14",
        "shift_type": "first",
        "task_description": "Assembly batch 40",
        "target_description": "Assemble 500 units",
        "briefing_summary": "Part shortage halted line at 13:00.",
        "target_outcome": "not_achieved",
        "reason_not_achieved": "Sub-assembly gasket stock depleted from supplier.",
        "responsible_person": "J. Doe (Supply Lead)",
        "next_shift_instructions": "Check incoming courier at 14:30. Resume line once gaskets arrive.",
    }

    resp = client.post("/api/shift-logs", json=payload)
    assert resp.status_code == 201
    log_data = resp.json()
    log_id = log_data["id"]
    assert log_data["handover_status"] == "pending"

    # Query pending handovers
    pending_resp = client.get(f"/api/shift-logs/pending-handover?department_id=1")
    assert pending_resp.status_code == 200
    pending_items = pending_resp.json()
    assert any(item["id"] == log_id for item in pending_items)


def test_handover_acknowledgement_workflow(client: TestClient, test_db):
    """Verifies incoming shift supervisor acknowledging prior shift pending handover."""
    # 1. Outgoing supervisor creates unachieved log
    create_supervisor(test_db, "sup_shift1", dept_id=1)
    login_user(client, "sup_shift1")

    out_resp = client.post("/api/shift-logs", json={
        "department_id": 1,
        "shift_date": "2026-10-14",
        "shift_type": "first",
        "task_description": "Production Run",
        "target_description": "Complete 400 components",
        "briefing_summary": "Unfinished 80 units due to calibrator error.",
        "target_outcome": "not_achieved",
        "reason_not_achieved": "Calibrator tool failed tolerance test.",
        "responsible_person": "Technician Mark",
        "next_shift_instructions": "Use backup calibrator B-2.",
    })
    assert out_resp.status_code == 201
    prior_log_id = out_resp.json()["id"]

    # Logout outgoing supervisor
    client.post("/api/auth/logout")

    # 2. Incoming supervisor logs in and submits shift 2 log acknowledging prior log
    create_supervisor(test_db, "sup_shift2", dept_id=1)
    login_user(client, "sup_shift2")

    in_resp = client.post("/api/shift-logs", json={
        "department_id": 1,
        "shift_date": "2026-10-14",
        "shift_type": "second",
        "task_description": "Calibrate and complete remaining 80 components.",
        "target_description": "Complete remaining 80 components plus 200 new units.",
        "briefing_summary": "Reviewed handover instructions; backup calibrator B-2 deployed.",
        "target_outcome": "achieved",
        "acknowledge_prior_log_id": prior_log_id,
        "acknowledgement_notes": "Handover accepted; verified backup tool operational.",
    })
    assert in_resp.status_code == 201

    # 3. Prior log should now have handover_status = 'acknowledged'
    detail_resp = client.get(f"/api/shift-logs/{prior_log_id}")
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert detail["handover_status"] == "acknowledged"
    assert len(detail["acknowledgements"]) == 1
    assert detail["acknowledgements"][0]["source_shift_log_id"] == prior_log_id

    # 4. Editing the acknowledged prior log must now be BLOCKED
    login_user(client, "sup_shift1")
    edit_resp = client.put(f"/api/shift-logs/{prior_log_id}", json={
        "task_description": "Altered task description",
        "target_description": "Altered target",
        "briefing_summary": "Altered briefing",
        "target_outcome": "not_achieved",
        "reason_not_achieved": "Some reason",
        "responsible_person": "Someone",
        "next_shift_instructions": "Some instructions",
    })
    assert edit_resp.status_code == 400
    assert "already been acknowledged" in edit_resp.json()["detail"]


def test_idor_prevent_editing_other_supervisor_log(client: TestClient, test_db):
    """Verifies that supervisor in another department cannot modify another department's shift log."""
    create_supervisor(test_db, "sup_author", dept_id=1)
    create_supervisor(test_db, "sup_attacker", dept_id=2)

    # Author creates log
    login_user(client, "sup_author")
    create_resp = client.post("/api/shift-logs", json={
        "department_id": 1,
        "shift_date": "2026-10-14",
        "shift_type": "first",
        "task_description": "Original task",
        "target_description": "Original target",
        "briefing_summary": "Original briefing",
        "target_outcome": "achieved",
    })
    log_id = create_resp.json()["id"]
    client.post("/api/auth/logout")

    # Attacker attempts to edit author's log
    login_user(client, "sup_attacker")
    tamper_resp = client.put(f"/api/shift-logs/{log_id}", json={
        "task_description": "Maliciously modified task",
        "target_description": "Malicious target",
        "briefing_summary": "Malicious briefing",
        "target_outcome": "achieved",
    })
    assert tamper_resp.status_code == 403
    assert "assigned department" in tamper_resp.json()["detail"].lower()


def test_department_supervisors_and_acknowledge_to_workflow(client: TestClient, test_db):
    """Verifies querying department supervisors and setting acknowledge_to_supervisor_id on logs."""
    sup1_id = create_supervisor(test_db, "sup_alpha", dept_id=1)
    sup2_id = create_supervisor(test_db, "sup_beta", dept_id=1)
    sup3_id = create_supervisor(test_db, "sup_other_dept", dept_id=2)

    login_user(client, "sup_alpha")


    # 1. Query supervisors in department 1
    dept_sups_resp = client.get("/api/departments/1/supervisors")
    assert dept_sups_resp.status_code == 200
    sups = dept_sups_resp.json()
    assert len(sups) == 2
    usernames = [s["username"] for s in sups]
    assert "sup_alpha" in usernames
    assert "sup_beta" in usernames
    assert "sup_other_dept" not in usernames

    # 2. Create shift log specifying Beta as acknowledge_to
    create_resp = client.post("/api/shift-logs", json={
        "department_id": 1,
        "shift_date": "2026-10-14",
        "shift_type": "first",
        "task_description": "Production Run Line A",
        "target_description": "Target 500 units",
        "briefing_summary": "Clean operations handover",
        "target_outcome": "achieved",
        "acknowledge_to_supervisor_id": sup2_id,
    })
    assert create_resp.status_code == 201
    log_data = create_resp.json()
    assert log_data["acknowledge_to_supervisor_id"] == sup2_id
    assert log_data["acknowledge_to_name"] == "Supervisor Sup_Beta"

    # 3. Verify in detail endpoint
    detail_resp = client.get(f"/api/shift-logs/{log_data['id']}")
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert detail["acknowledge_to_supervisor_id"] == sup2_id
    assert detail["acknowledge_to_name"] == "Supervisor Sup_Beta"


def test_create_shift_log_with_optional_kpis_and_briefing(client: TestClient, test_db):
    """Verifies creating a shift log with empty kpis and empty briefing_summary succeeds."""
    create_supervisor(test_db, "sup_opt", dept_id=1)
    login_user(client, "sup_opt")

    create_resp = client.post("/api/shift-logs", json={
        "department_id": 1,
        "shift_date": "2026-10-15",
        "shift_type": "first",
        "briefing_summary": "",
        "kpis": [],
    })
    assert create_resp.status_code == 201
    data = create_resp.json()
    assert data["briefing_summary"] == ""
    assert data["target_outcome"] == "achieved"
    assert data["kpis"] == []


def test_my_pending_notifications_for_assigned_supervisor(client: TestClient, test_db):
    """Verifies my-pending-notifications returns unacknowledged logs assigned to the logged-in supervisor."""
    create_supervisor(test_db, "manoj_sup", dept_id=1)
    pranav_id = create_supervisor(test_db, "pranav_sup", dept_id=1)

    login_user(client, "manoj_sup")
    create_resp = client.post("/api/shift-logs", json={
        "department_id": 1,
        "shift_date": "2026-11-26",
        "shift_type": "first",
        "briefing_summary": "Handover to Pranav",
        "acknowledge_to_supervisor_id": pranav_id,
        "kpis": [],
    })
    assert create_resp.status_code == 201
    created_id = create_resp.json()["id"]

    # Manoj has 0 pending notifications assigned to him
    manoj_notif = client.get("/api/shift-logs/my-pending-notifications")
    assert manoj_notif.status_code == 200
    assert manoj_notif.json()["count"] == 0

    # Pranav logs in and sees 1 pending notification from Manoj
    client.post("/api/auth/logout")
    login_user(client, "pranav_sup")
    pranav_notif = client.get("/api/shift-logs/my-pending-notifications")
    assert pranav_notif.status_code == 200
    body = pranav_notif.json()
    assert body["count"] == 1
    assert body["items"][0]["id"] == created_id
    assert body["items"][0]["supervisor_name"] == "Supervisor Manoj_Sup"




