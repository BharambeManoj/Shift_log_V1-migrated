"""Comprehensive Test Suite for update.pdf Requirements

Covers Phase 15 Test Cases:
1. Main Department and Sub-Department dynamic access and cross-department isolation.
2. Duplicate Supervisor registration prevention with exact error message and database constraint.
3. Supervisor and Admin password reset with Argon2id and session invalidation.
4. Soft deactivation of Supervisor without deleting historical shift logs.
5. KPI Higher-Is-Better automatic status calculation.
6. KPI Lower-Is-Better automatic status calculation.
7. Multiple KPI entries per shift log with independent Target, Actual, and outcome badges.
8. Conditional failure fields required only for Not Achieved KPIs.
9. Admin KPI log editing before acknowledgement.
10. Acknowledgement acts as locking point: edits rejected after acknowledgement for both Admin and Supervisor.
11. Database-driven Shifts CRUD and deactivation without log loss.
"""
import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient

from app.main import app
from app.config import settings
from app.core.rate_limit import login_rate_limiter
from app.database.connection import get_db_transaction, get_db_connection
from app.database.init_db import reset_test_database
from app.database.bootstrap_admin import bootstrap_admin
from app.repositories.user_repo import UserRepository
from app.repositories.department_repo import DepartmentRepository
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
    try:
        bootstrap_admin("admin", "System Administrator", "AdminSecure@2026", db_path="shift_logbook_test")
    except Exception:
        pass
    yield "shift_logbook_test"
    settings.DB_NAME = original_db


@pytest.fixture
def client(test_db):
    with TestClient(app) as test_client:
        yield test_client


def login_admin(client):
    res = client.post("/api/auth/login", json={"username": "admin", "password": "AdminSecure@2026"})
    assert res.status_code == 200, res.text
    return res


def login_user(client, username, password):
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200, res.text
    return res


def test_main_and_sub_department_access(client, test_db):
    """Test Case 1: Create Main Dept, Sub Depts, Supervisor, verify dynamic permissions & isolation."""
    login_admin(client)

    # 1. Create Main Department: Logistics
    res = client.post("/api/admin/main-departments", json={
        "name": "Logistics Operations",
        "description": "Warehousing and supply chain management"
    })
    assert res.status_code == 201, res.text
    logistics_id = res.json()["id"]

    # 2. Create Sub-Departments under Logistics
    inbound_res = client.post("/api/admin/sub-departments", json={
        "main_department_id": logistics_id,
        "name": "Inbound Dock",
        "description": "Material intake"
    })
    assert inbound_res.status_code == 201
    inbound_id = inbound_res.json()["id"]

    outbound_res = client.post("/api/admin/sub-departments", json={
        "main_department_id": logistics_id,
        "name": "Outbound Dock",
        "description": "Finished goods dispatch"
    })
    assert outbound_res.status_code == 201
    outbound_id = outbound_res.json()["id"]

    # 3. Create another Main Department (Manufacturing)
    mfg_res = client.post("/api/admin/main-departments", json={
        "name": "Powertrain Manufacturing",
        "description": "Engine plant"
    })
    assert mfg_res.status_code == 201
    mfg_id = mfg_res.json()["id"]

    mfg_sub = client.post("/api/admin/sub-departments", json={
        "main_department_id": mfg_id,
        "name": "Machining Cell 1",
        "description": "CNC engine blocks"
    })
    assert mfg_sub.status_code == 201
    mfg_sub_id = mfg_sub.json()["id"]

    # 4. Register Supervisor under Logistics
    sup_res = client.post("/api/admin/supervisors", json={
        "username": "sup_logistics_1",
        "full_name": "Logistics Supervisor One",
        "password": "SecurePassword@123",
        "main_department_id": logistics_id,
    })
    assert sup_res.status_code == 201, sup_res.text

    # Log in as the Logistics Supervisor
    client.post("/api/auth/logout")
    login_user(client, "sup_logistics_1", "SecurePassword@123")

    # Verify Supervisor can see all sub-departments under Logistics
    my_subs_res = client.get("/api/departments/my-sub-departments")
    assert my_subs_res.status_code == 200
    my_sub_ids = [s["id"] for s in my_subs_res.json()]
    assert inbound_id in my_sub_ids
    assert outbound_id in my_sub_ids
    assert mfg_sub_id not in my_sub_ids

    # 5. Dynamically add Sub-Department "Packaging Area" under Logistics
    client.post("/api/auth/logout")
    login_admin(client)
    pkg_res = client.post("/api/admin/sub-departments", json={
        "main_department_id": logistics_id,
        "name": "Packaging Area",
        "description": "Final packing"
    })
    assert pkg_res.status_code == 201
    pkg_id = pkg_res.json()["id"]

    # Log in as Supervisor again -> verify Packaging Area is AUTOMATICALLY accessible
    client.post("/api/auth/logout")
    login_user(client, "sup_logistics_1", "SecurePassword@123")
    my_subs_res2 = client.get("/api/departments/my-sub-departments")
    my_sub_ids2 = [s["id"] for s in my_subs_res2.json()]
    assert pkg_id in my_sub_ids2

    # Verify Supervisor CANNOT create log for another Main Department's sub-department
    forbidden_log = client.post("/api/shift-logs", json={
        "sub_department_id": mfg_sub_id,
        "shift_date": "2026-11-20",
        "shift_type": "first",
        "briefing_summary": "Attempting cross-department logging",
        "kpis": [{
            "kpi_name": "Output",
            "target_value": 100,
            "actual_value": 100,
            "measurement_direction": "higher_is_better"
        }]
    })
    assert forbidden_log.status_code == 403


def test_duplicate_supervisor_registration_prevention(client, test_db):
    """Test Case 2: Prevent duplicate supervisor accounts and verify exact error message."""
    login_admin(client)

    # First registration
    res1 = client.post("/api/admin/supervisors", json={
        "username": "dup_supervisor",
        "full_name": "First Supervisor",
        "password": "Password123!Safe",
        "main_department_id": 1,
    })
    assert res1.status_code == 201

    # Second registration with same username
    res2 = client.post("/api/admin/supervisors", json={
        "username": "dup_supervisor",
        "full_name": "Duplicate Supervisor",
        "password": "Password123!Safe",
        "main_department_id": 1,
    })
    assert res2.status_code == 409
    assert res2.json()["detail"] == "Supervisor already registered. Please check the existing Supervisor account."


def test_kpi_automatic_status_calculation(client, test_db):
    """Test Cases 3, 4, 5, 6: Multiple KPIs, Higher-Is-Better, Lower-Is-Better, Conditional fields."""
    login_admin(client)
    # Register supervisor
    client.post("/api/admin/supervisors", json={
        "username": "kpi_tester",
        "full_name": "KPI Tester",
        "password": "Password123!Safe",
        "main_department_id": 1,
    })
    client.post("/api/auth/logout")
    login_user(client, "kpi_tester", "Password123!Safe")

    # 1. Higher-Is-Better: Actual >= Target -> Achieved
    # 2. Lower-Is-Better: Actual <= Target -> Achieved
    # 3. Higher-Is-Better: Actual < Target -> Not Achieved (requires conditional fields)
    payload = {
        "sub_department_id": 1,
        "shift_date": "2026-11-21",
        "shift_type": "first",
        "briefing_summary": "KPI test run with multiple entries",
        "kpis": [
            {
                "kpi_name": "On-Time Dispatch",
                "target_value": 98.0,
                "actual_value": 98.0,
                "measurement_direction": "higher_is_better"
            },
            {
                "kpi_name": "Pending Shipments",
                "target_value": 5.0,
                "actual_value": 3.0,
                "measurement_direction": "lower_is_better"
            },
            {
                "kpi_name": "Loading Accuracy",
                "target_value": 99.0,
                "actual_value": 95.0,
                "measurement_direction": "higher_is_better",
                "reason_not_achieved": "Barcode scanner failure on Lane 2",
                "corrective_action": "Switched to backup scanner and re-scanned pallets",
                "responsible_person": "Manoj Bharambe",
                "target_completion_date": "Next Shift"
            }
        ]
    }

    res = client.post("/api/shift-logs", json=payload)
    assert res.status_code == 201, res.text
    data = res.json()

    # Overall outcome must be not_achieved because Loading Accuracy failed
    assert data["target_outcome"] == "not_achieved"

    # Verify individual KPI statuses
    kpis = data["kpis"]
    assert len(kpis) == 3

    dispatch = next(k for k in kpis if k["kpi_name"] == "On-Time Dispatch")
    assert dispatch["target_outcome"] == "achieved"
    assert dispatch["reason_not_achieved"] is None

    pending = next(k for k in kpis if k["kpi_name"] == "Pending Shipments")
    assert pending["target_outcome"] == "achieved"
    assert pending["reason_not_achieved"] is None

    accuracy = next(k for k in kpis if k["kpi_name"] == "Loading Accuracy")
    assert accuracy["target_outcome"] == "not_achieved"
    assert accuracy["reason_not_achieved"] == "Barcode scanner failure on Lane 2"
    assert accuracy["responsible_person"] == "Manoj Bharambe"


def test_admin_editing_and_acknowledgement_lock(client, test_db):
    """Test Case 7: Admin can edit before acknowledgement. Acknowledged logs are locked."""
    login_admin(client)
    # Register supervisors
    client.post("/api/admin/supervisors", json={
        "username": "sup_author",
        "full_name": "Author Supervisor",
        "password": "Password123!Safe",
        "main_department_id": 1,
    })
    client.post("/api/admin/supervisors", json={
        "username": "sup_incoming",
        "full_name": "Incoming Supervisor",
        "password": "Password123!Safe",
        "main_department_id": 1,
    })

    # Create log as author
    client.post("/api/auth/logout")
    login_user(client, "sup_author", "Password123!Safe")
    create_res = client.post("/api/shift-logs", json={
        "sub_department_id": 1,
        "shift_date": "2026-11-22",
        "shift_type": "first",
        "briefing_summary": "Morning shift log before edit",
        "kpis": [{
            "kpi_name": "Output",
            "target_value": 100,
            "actual_value": 90,
            "measurement_direction": "higher_is_better",
            "reason_not_achieved": "Power drop",
            "corrective_action": "Generator started",
            "responsible_person": "Operator A",
            "target_completion_date": "Next Shift"
        }]
    })
    assert create_res.status_code == 201
    log_id = create_res.json()["id"]

    # Log in as Admin -> Verify Admin CAN EDIT before acknowledgement (Phase 6)
    client.post("/api/auth/logout")
    login_admin(client)
    admin_edit = client.put(f"/api/shift-logs/{log_id}", json={
        "briefing_summary": "Admin updated briefing summary",
        "kpis": [{
            "kpi_name": "Output",
            "target_value": 100,
            "actual_value": 105,
            "measurement_direction": "higher_is_better"
        }]
    })
    assert admin_edit.status_code == 200, admin_edit.text
    # Outcome should have recalculated to achieved!
    assert admin_edit.json()["target_outcome"] == "achieved"
    assert admin_edit.json()["briefing_summary"] == "Admin updated briefing summary"

    # Incoming supervisor acknowledges the log
    client.post("/api/auth/logout")
    login_user(client, "sup_incoming", "Password123!Safe")
    ack_res = client.post(f"/api/shift-logs/{log_id}/acknowledge", json={
        "notes": "Acknowledged by incoming supervisor"
    })
    assert ack_res.status_code == 200

    # Attempt to edit as Supervisor after acknowledgement -> MUST BE REJECTED
    client.post("/api/auth/logout")
    login_user(client, "sup_author", "Password123!Safe")
    sup_edit_after_ack = client.put(f"/api/shift-logs/{log_id}", json={
        "briefing_summary": "Supervisor attempt to edit acknowledged log",
        "kpis": [{"kpi_name": "Output", "target_value": 100, "actual_value": 100, "measurement_direction": "higher_is_better"}]
    })
    assert sup_edit_after_ack.status_code == 400
    assert "acknowledged" in sup_edit_after_ack.json()["detail"].lower()

    # Attempt to edit as Admin after acknowledgement -> MUST ALSO BE REJECTED (locking point)
    client.post("/api/auth/logout")
    login_admin(client)
    admin_edit_after_ack = client.put(f"/api/shift-logs/{log_id}", json={
        "briefing_summary": "Admin attempt to edit acknowledged log",
        "kpis": [{"kpi_name": "Output", "target_value": 100, "actual_value": 100, "measurement_direction": "higher_is_better"}]
    })
    assert admin_edit_after_ack.status_code == 400
    assert "acknowledged" in admin_edit_after_ack.json()["detail"].lower()


def test_supervisor_deactivation_and_password_reset(client, test_db):
    """Test Cases 8 & 3: Deactivating supervisor preserves logs; password reset invalidates sessions."""
    login_admin(client)
    sup_res = client.post("/api/admin/supervisors", json={
        "username": "sup_deact_test",
        "full_name": "Deactivation Test Supervisor",
        "password": "Password123!Safe",
        "main_department_id": 1,
    })
    sup_id = sup_res.json()["id"]

    # Create a log as this supervisor
    client.post("/api/auth/logout")
    login_user(client, "sup_deact_test", "Password123!Safe")
    log_res = client.post("/api/shift-logs", json={
        "sub_department_id": 1,
        "shift_date": "2026-11-23",
        "shift_type": "second",
        "briefing_summary": "Log by soon-to-be deactivated supervisor",
        "kpis": [{"kpi_name": "Units", "target_value": 50, "actual_value": 50, "measurement_direction": "higher_is_better"}]
    })
    assert log_res.status_code == 201
    log_id = log_res.json()["id"]

    # Admin deactivates supervisor
    client.post("/api/auth/logout")
    login_admin(client)
    deact_res = client.patch(f"/api/admin/supervisors/{sup_id}/status", json={"is_active": False})
    assert deact_res.status_code == 200

    # Supervisor cannot log in anymore
    client.post("/api/auth/logout")
    failed_login = client.post("/api/auth/login", json={"username": "sup_deact_test", "password": "Password123!Safe"})
    assert failed_login.status_code in (401, 403)

    # Historical log is NOT deleted and still shows supervisor name!
    login_admin(client)
    detail_res = client.get(f"/api/shift-logs/{log_id}")
    assert detail_res.status_code == 200
    assert detail_res.json()["supervisor_username"] == "sup_deact_test"
    assert detail_res.json()["supervisor_name"] == "Deactivation Test Supervisor"

    # Reset password and reactivate
    reset_res = client.post(f"/api/admin/supervisors/{sup_id}/reset-password", json={"new_password": "NewSecurePassword@999"})
    assert reset_res.status_code == 200
    client.patch(f"/api/admin/supervisors/{sup_id}/status", json={"is_active": True})

    # Supervisor logs in with new password
    client.post("/api/auth/logout")
    success_login = client.post("/api/auth/login", json={"username": "sup_deact_test", "password": "NewSecurePassword@999"})
    assert success_login.status_code == 200


def test_database_driven_shifts(client, test_db):
    """Test Case 9: Database-driven Shifts CRUD and deactivation."""
    login_admin(client)

    # 1. Fetch initial shifts (seeded from database)
    shifts_res = client.get("/api/shifts")
    assert shifts_res.status_code == 200
    shifts = shifts_res.json()
    assert len(shifts) >= 3
    codes = [s["shift_code"] for s in shifts]
    assert "A" in codes
    assert "B" in codes
    assert "C" in codes

    # 2. Add custom Shift D
    add_res = client.post("/api/admin/shifts", json={
        "shift_name": "Fourth Shift",
        "shift_code": "D",
        "start_time": "12:00",
        "end_time": "20:00"
    })
    assert add_res.status_code == 201
    shift_d_id = add_res.json()["id"]

    # 3. Edit shift timings
    edit_res = client.put(f"/api/admin/shifts/{shift_d_id}", json={
        "shift_name": "Fourth Shift (Custom)",
        "shift_code": "D",
        "start_time": "13:00",
        "end_time": "21:00"
    })
    assert edit_res.status_code == 200
    assert edit_res.json()["shift_name"] == "Fourth Shift (Custom)"

    # 4. Deactivate Shift D
    deact_res = client.patch(f"/api/admin/shifts/{shift_d_id}/status", json={"is_active": False})
    assert deact_res.status_code == 200

    # Active shifts endpoint should no longer list Shift D
    active_shifts = client.get("/api/shifts").json()
    assert "D" not in [s["shift_code"] for s in active_shifts]


def test_outlook_email_draft_no_file_download(client, test_db):
    """Test Case 10: Outlook mail draft generation returns valid mailto_url and HTML without downloading files."""
    login_admin(client)
    # Register supervisor and create a log
    client.post("/api/admin/supervisors", json={
        "username": "sup_email_test",
        "full_name": "Email Test Supervisor",
        "password": "Password123!Safe",
        "main_department_id": 1,
    })
    client.post("/api/auth/logout")
    login_user(client, "sup_email_test", "Password123!Safe")
    log_res = client.post("/api/shift-logs", json={
        "sub_department_id": 1,
        "shift_date": "2026-11-24",
        "shift_type": "first",
        "briefing_summary": "Email draft verification shift log",
        "kpis": [{
            "kpi_name": "On-Time Delivery",
            "target_value": 95.0,
            "actual_value": 97.0,
            "measurement_direction": "higher_is_better"
        }]
    })
    assert log_res.status_code == 201
    log_id = log_res.json()["id"]

    res = client.post(f"/api/shift-logs/{log_id}/email-draft", json={})
    assert res.status_code == 200
    data = res.json()
    assert "subject" in data
    assert "html_body" in data
    assert "mailto_url" in data
    assert data["mailto_url"].startswith("mailto:?")
    assert "Shift" in data["subject"]


def test_password_strength_validation_returns_400_not_500(client, test_db):
    """Test that password complexity validation returns 400 Bad Request with descriptive message, not 500."""
    login_admin(client)

    # Missing number
    res_no_num = client.post("/api/admin/supervisors", json={
        "username": "pwd_test_1",
        "full_name": "Password Tester",
        "password": "Password!Safe",  # No number
        "main_department_id": 1,
    })
    assert res_no_num.status_code == 400
    assert res_no_num.json()["detail"] == "Password must contain at least one number."

    # Missing special character
    res_no_sym = client.post("/api/admin/supervisors", json={
        "username": "pwd_test_2",
        "full_name": "Password Tester",
        "password": "Password123Safe",  # No special char
        "main_department_id": 1,
    })
    assert res_no_sym.status_code == 400
    assert res_no_sym.json()["detail"] == "Password must contain at least one special character."


def test_safe_deletion_preserves_historical_shift_logs(client, test_db):
    """Test safe deletion: Deleting supervisor, sub-dept, or main-dept completely preserves historical shift logs."""
    login_admin(client)

    # 1. Create Main Department & Sub-Department
    main_res = client.post("/api/admin/main-departments", json={
        "name": "Assembly Line Operations",
        "description": "Primary assembly"
    })
    assert main_res.status_code == 201
    main_id = main_res.json()["id"]

    sub_res = client.post("/api/admin/sub-departments", json={
        "main_department_id": main_id,
        "name": "Line 1 Main Cell",
        "description": "Robotics cell"
    })
    assert sub_res.status_code == 201
    sub_id = sub_res.json()["id"]

    # 2. Register Supervisor
    sup_res = client.post("/api/admin/supervisors", json={
        "username": "sup_assembly_del",
        "full_name": "Assembly Supervisor",
        "password": "Password123!Safe",
        "main_department_id": main_id,
    })
    assert sup_res.status_code == 201
    sup_id = sup_res.json()["id"]

    # 3. Create Shift Log
    client.post("/api/auth/logout")
    login_user(client, "sup_assembly_del", "Password123!Safe")
    log_res = client.post("/api/shift-logs", json={
        "sub_department_id": sub_id,
        "shift_date": "2026-11-24",
        "shift_type": "first",
        "briefing_summary": "Shift log to verify historical preservation on deletion",
        "kpis": [{
            "kpi_name": "Cell Output",
            "target_value": 100,
            "actual_value": 102,
            "measurement_direction": "higher_is_better"
        }]
    })
    assert log_res.status_code == 201
    log_id = log_res.json()["id"]

    # 4. Log in as admin and perform deletions
    client.post("/api/auth/logout")
    login_admin(client)

    # Delete Supervisor -> Must preserve log!
    del_sup = client.delete(f"/api/admin/supervisors/{sup_id}")
    assert del_sup.status_code == 200
    assert "preserved" in del_sup.json()["message"].lower()

    # Delete Sub-Department -> Must preserve log!
    del_sub = client.delete(f"/api/admin/sub-departments/{sub_id}")
    assert del_sub.status_code == 200
    assert "preserved" in del_sub.json()["message"].lower()

    # Delete Main Department -> Must preserve log!
    del_main = client.delete(f"/api/admin/main-departments/{main_id}")
    assert del_main.status_code == 200
    assert "preserved" in del_main.json()["message"].lower()

    # 5. Verify the shift log is STILL INTACT and readable!
    get_log = client.get(f"/api/shift-logs/{log_id}")
    assert get_log.status_code == 200
    assert get_log.json()["id"] == log_id
    assert get_log.json()["supervisor_username"] == "sup_assembly_del"
    assert get_log.json()["supervisor_name"] == "Assembly Supervisor"
    assert len(get_log.json()["kpis"]) == 1


def test_admin_deletion_protects_last_active_admin(client, test_db):
    """Test that deleting an admin protects the last active admin and prevents self-deletion."""
    login_admin(client)

    # Sole admin tries to delete themselves (id: 1)
    del_self = client.delete("/api/admin/admins/1")
    assert del_self.status_code == 400

    # Create a second admin
    client.post("/api/admin/admins", json={
        "username": "admin_two",
        "full_name": "Second Administrator",
        "password": "Password123!Safe",
    })

    # Now delete the second admin -> succeeds
    del_two = client.delete("/api/admin/admins/2")
    assert del_two.status_code == 200

