"""Automated Test Suite for Today's Shift Logs Dashboard, Shift Deletion, and Permanent Historical Data Retention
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
from app.repositories.department_repo import DepartmentRepository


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


# -----------------------------------------------------------------------------
# FEATURE 1: TODAY'S SHIFT LOGS (EXACTLY 3 FIXED CARDS)
# -----------------------------------------------------------------------------
def test_today_shifts_exactly_three_cards(client, test_db):
    """Verify endpoint returns exactly three main cards (A, B, C) with timings from database."""
    login_admin(client)

    # Even if custom shift D exists, Today's Shift Logs MUST always have exactly 3 cards
    client.post("/api/admin/shifts", json={
        "shift_name": "Fourth Shift",
        "shift_code": "D",
        "start_time": "10:00",
        "end_time": "18:00",
    })

    today_res = client.get("/api/shift-logs/today")
    assert today_res.status_code == 200
    data = today_res.json()

    assert "shifts" in data
    assert len(data["shifts"]) == 3, f"Expected exactly 3 cards, got {len(data['shifts'])}"

    codes = [s["shift_code"] for s in data["shifts"]]
    assert codes == ["A", "B", "C"]

    # Verify shift timings come from database
    shift_a = next(s for s in data["shifts"] if s["shift_code"] == "A")
    assert shift_a["start_time"] == "06:00"
    assert shift_a["end_time"] == "14:00"
    assert shift_a["performance_summary"]["overall_outcome"] == "No Logs"
    assert len(shift_a["records"]) == 0


def test_today_shifts_kpi_information_and_outcome_calculation(client, test_db):
    """Verify KPI information, outcomes, supervisor assignment, and empty state."""
    login_admin(client)

    # 1. Create a Supervisor under Main Department 1 (Assembly Line 1)
    client.post("/api/admin/supervisors", json={
        "username": "sup_today_test",
        "full_name": "Today Shift Supervisor",
        "password": "Password123!Safe",
        "main_department_id": 1,
    })

    client.post("/api/auth/logout")
    login_user(client, "sup_today_test", "Password123!Safe")

    target_date = "2026-11-24"

    # 2. First Shift: 1 Achieved KPI and 1 Not Achieved KPI -> Overall outcome must be 'Not Achieved'
    res_a = client.post("/api/shift-logs", json={
        "sub_department_id": 1,
        "shift_date": target_date,
        "shift_type": "first",
        "briefing_summary": "First shift production morning log",
        "responsible_person": "Operator Lead Alice",
        "kpis": [
            {
                "kpi_name": "Line Throughput",
                "target_value": 100,
                "actual_value": 105,
                "measurement_direction": "higher_is_better"
            },
            {
                "kpi_name": "Quality Defect Rate",
                "target_value": 2,
                "actual_value": 5,
                "measurement_direction": "lower_is_better",
                "reason_not_achieved": "Tooling misalignment on station 3",
                "corrective_action": "Recalibrate torque head",
                "responsible_person": "Operator Lead Alice"
            }
        ]
    })
    assert res_a.status_code == 201

    # 3. Second Shift: 2 Achieved KPIs -> Overall outcome must be 'Achieved'
    res_b = client.post("/api/shift-logs", json={
        "sub_department_id": 1,
        "shift_date": target_date,
        "shift_type": "second",
        "briefing_summary": "Second shift afternoon log",
        "responsible_person": "Operator Lead Bob",
        "kpis": [
            {
                "kpi_name": "Line Throughput",
                "target_value": 90,
                "actual_value": 95,
                "measurement_direction": "higher_is_better"
            },
            {
                "kpi_name": "Downtime Minutes",
                "target_value": 15,
                "actual_value": 10,
                "measurement_direction": "lower_is_better"
            }
        ]
    })
    assert res_b.status_code == 201

    # Leave Third Shift without records

    # 4. Query Today's Shift Logs with the date filter
    today_res = client.get(f"/api/shift-logs/today?shift_date={target_date}")
    assert today_res.status_code == 200
    shifts = today_res.json()["shifts"]
    assert len(shifts) == 3

    # Check First Shift (A)
    card_a = next(s for s in shifts if s["shift_code"] == "A")
    assert card_a["performance_summary"]["overall_outcome"] == "Not Achieved"
    assert card_a["performance_summary"]["total_kpis"] == 2
    assert card_a["performance_summary"]["achieved_kpis"] == 1
    assert card_a["performance_summary"]["unachieved_kpis"] == 1
    assert len(card_a["records"]) == 1
    assert card_a["records"][0]["supervisor_name"] == "Today Shift Supervisor"
    assert card_a["records"][0]["responsible_person"] == "Operator Lead Alice"
    assert len(card_a["records"][0]["kpis"]) == 2

    # Check Second Shift (B)
    card_b = next(s for s in shifts if s["shift_code"] == "B")
    assert card_b["performance_summary"]["overall_outcome"] == "Achieved"
    assert card_b["performance_summary"]["total_kpis"] == 2
    assert card_b["performance_summary"]["achieved_kpis"] == 2
    assert card_b["performance_summary"]["unachieved_kpis"] == 0
    assert len(card_b["records"]) == 1

    # Check Third Shift (C) -> Empty State
    card_c = next(s for s in shifts if s["shift_code"] == "C")
    assert card_c["performance_summary"]["overall_outcome"] == "No Logs"
    assert len(card_c["records"]) == 0
    assert card_c["performance_summary"]["total_logs"] == 0


def test_today_shifts_multiple_logs_displayed_separately(client, test_db):
    """Verify that multiple shift logs for the same shift appear separately within the same card."""
    login_admin(client)

    # Create 2 Sub-Departments under Main Dept 1
    sub1_res = client.post("/api/admin/sub-departments", json={
        "main_department_id": 1,
        "name": "SubCell Alpha",
    })
    sub2_res = client.post("/api/admin/sub-departments", json={
        "main_department_id": 1,
        "name": "SubCell Beta",
    })
    sub1_id = sub1_res.json()["id"]
    sub2_id = sub2_res.json()["id"]

    # Register supervisor
    client.post("/api/admin/supervisors", json={
        "username": "sup_multi_cell",
        "full_name": "Multi Cell Supervisor",
        "password": "Password123!Safe",
        "main_department_id": 1,
    })

    client.post("/api/auth/logout")
    login_user(client, "sup_multi_cell", "Password123!Safe")

    target_date = "2026-11-24"

    # Create log for SubCell Alpha on First Shift
    res1 = client.post("/api/shift-logs", json={
        "sub_department_id": sub1_id,
        "shift_date": target_date,
        "shift_type": "first",
        "briefing_summary": "Alpha Cell log",
        "kpis": [{"kpi_name": "Output A", "target_value": 50, "actual_value": 52, "measurement_direction": "higher_is_better"}]
    })
    assert res1.status_code == 201, res1.text

    # Create log for SubCell Beta on First Shift
    res2 = client.post("/api/shift-logs", json={
        "sub_department_id": sub2_id,
        "shift_date": target_date,
        "shift_type": "first",
        "briefing_summary": "Beta Cell log",
        "kpis": [{"kpi_name": "Output B", "target_value": 40, "actual_value": 45, "measurement_direction": "higher_is_better"}]
    })
    assert res2.status_code == 201, res2.text

    today_res = client.get(f"/api/shift-logs/today?shift_date={target_date}")
    assert today_res.status_code == 200
    card_a = next(s for s in today_res.json()["shifts"] if s["shift_code"] == "A")

    # Both records are listed separately within Card A
    assert len(card_a["records"]) == 2
    sub_names = [r["sub_department_name"] for r in card_a["records"]]
    assert "SubCell Alpha" in sub_names
    assert "SubCell Beta" in sub_names


def test_today_shifts_supervisor_department_isolation(client, test_db):
    """Verify supervisor cannot view shift logs of other main departments in Today's Shift Logs."""
    login_admin(client)

    # Supervisor 1 under Dept 1 (Assembly Line 1)
    client.post("/api/admin/supervisors", json={
        "username": "sup_dept1",
        "full_name": "Supervisor Dept One",
        "password": "Password123!Safe",
        "main_department_id": 1,
    })

    # Supervisor 2 under Dept 2 (Machining & Fabrication)
    client.post("/api/admin/supervisors", json={
        "username": "sup_dept2",
        "full_name": "Supervisor Dept Two",
        "password": "Password123!Safe",
        "main_department_id": 2,
    })

    target_date = "2026-11-24"

    # Create log for Dept 2 (Sub-dept 3 is under Dept 2 in seed data)
    client.post("/api/auth/logout")
    login_user(client, "sup_dept2", "Password123!Safe")
    client.post("/api/shift-logs", json={
        "sub_department_id": 3,
        "shift_date": target_date,
        "shift_type": "first",
        "briefing_summary": "Machining cell log",
        "kpis": [{"kpi_name": "Parts Milled", "target_value": 80, "actual_value": 80, "measurement_direction": "higher_is_better"}]
    })

    # Now login as Supervisor 1 (under Dept 1)
    client.post("/api/auth/logout")
    login_user(client, "sup_dept1", "Password123!Safe")

    today_res = client.get(f"/api/shift-logs/today?shift_date={target_date}")
    assert today_res.status_code == 200
    card_a = next(s for s in today_res.json()["shifts"] if s["shift_code"] == "A")
    # Must NOT see Dept 2's log!
    assert len(card_a["records"]) == 0

    # Admin CAN see it
    client.post("/api/auth/logout")
    login_admin(client)
    admin_res = client.get(f"/api/shift-logs/today?shift_date={target_date}")
    card_a_admin = next(s for s in admin_res.json()["shifts"] if s["shift_code"] == "A")
    assert len(card_a_admin["records"]) == 1


def test_today_shifts_multi_factor_filters(client, test_db):
    """Verify that Today's Shift Logs endpoint filters by sub_department, supervisor, target_outcome, and search."""
    login_admin(client)
    target_date = "2026-11-24"

    # Create two supervisors under different sub-departments
    client.post("/api/admin/supervisors", json={
        "username": "filter_sup_1",
        "full_name": "Supervisor Alpha One",
        "password": "Password123!Safe",
        "main_department_id": 1,
    })
    client.post("/api/admin/supervisors", json={
        "username": "filter_sup_2",
        "full_name": "Supervisor Beta Two",
        "password": "Password123!Safe",
        "main_department_id": 1,
    })

    # Log 1: Shift A, Sup 1, Achieved
    client.post("/api/auth/logout")
    login_user(client, "filter_sup_1", "Password123!Safe")
    client.post("/api/shift-logs", json={
        "sub_department_id": 1,
        "shift_date": target_date,
        "shift_type": "first",
        "briefing_summary": "Hydraulic line Alpha running smooth",
        "responsible_person": "Operator Alex",
        "kpis": [{"kpi_name": "Line OEE", "target_value": 85, "actual_value": 90, "measurement_direction": "higher_is_better"}]
    })

    # Log 2: Shift A, Sup 2, Not Achieved
    client.post("/api/auth/logout")
    login_user(client, "filter_sup_2", "Password123!Safe")
    client.post("/api/shift-logs", json={
        "sub_department_id": 2,
        "shift_date": target_date,
        "shift_type": "first",
        "briefing_summary": "Robotics cell calibration failure",
        "responsible_person": "Tech Brian",
        "kpis": [{
            "kpi_name": "PPM Scrap",
            "target_value": 10,
            "actual_value": 35,
            "measurement_direction": "lower_is_better",
            "reason_not_achieved": "Gripper jammed",
            "corrective_action": "Replaced gripper",
            "responsible_person": "Tech Brian"
        }]
    })

    # Login as Admin to test all filters
    client.post("/api/auth/logout")
    login_admin(client)

    # 1. Filter by target_outcome=achieved
    res_achieved = client.get(f"/api/shift-logs/today?shift_date={target_date}&target_outcome=achieved")
    assert res_achieved.status_code == 200
    card_a = next(s for s in res_achieved.json()["shifts"] if s["shift_code"] == "A")
    assert len(card_a["records"]) == 1
    assert card_a["records"][0]["supervisor_username"] == "filter_sup_1"

    # 2. Filter by search keyword "Robotics"
    res_search = client.get(f"/api/shift-logs/today?shift_date={target_date}&search=Robotics")
    assert res_search.status_code == 200
    card_a_search = next(s for s in res_search.json()["shifts"] if s["shift_code"] == "A")
    assert len(card_a_search["records"]) == 1
    assert card_a_search["records"][0]["supervisor_username"] == "filter_sup_2"

    # 3. Filter by sub_department_id=1
    res_subdept = client.get(f"/api/shift-logs/today?shift_date={target_date}&sub_department_id=1")
    assert res_subdept.status_code == 200
    card_a_sub = next(s for s in res_subdept.json()["shifts"] if s["shift_code"] == "A")
    assert len(card_a_sub["records"]) == 1
    assert card_a_sub["records"][0]["sub_department_id"] == 1


# -----------------------------------------------------------------------------
# FEATURE 2: SAFE SHIFT DELETION & BLOCKING RULES
# -----------------------------------------------------------------------------
def test_shift_deletion_scenarios_and_protection(client, test_db):
    """Test Shift Deletion: Unused shifts can be deleted; used shifts are permanently blocked."""
    login_admin(client)

    # 1. Create unused custom Shift E
    create_res = client.post("/api/admin/shifts", json={
        "shift_name": "Fifth Shift",
        "shift_code": "E",
        "start_time": "18:00",
        "end_time": "02:00",
    })
    assert create_res.status_code == 201
    shift_e_id = create_res.json()["id"]

    # Scenario A: Shift Has No Historical References -> Permanent Deletion Allowed
    del_res = client.delete(f"/api/admin/shifts/{shift_e_id}")
    assert del_res.status_code == 200
    assert "deleted successfully" in del_res.json()["message"].lower()

    # Verify removed from database
    shifts_res = client.get("/api/admin/shifts")
    codes = [s["shift_code"] for s in shifts_res.json()]
    assert "E" not in codes

    # Scenario B: Shift Has Historical References (e.g. Shift A or B has logs)
    # Create supervisor and log for Shift A
    client.post("/api/admin/supervisors", json={
        "username": "sup_shift_del_test",
        "full_name": "Shift Delete Test Supervisor",
        "password": "Password123!Safe",
        "main_department_id": 1,
    })
    client.post("/api/auth/logout")
    login_user(client, "sup_shift_del_test", "Password123!Safe")
    client.post("/api/shift-logs", json={
        "sub_department_id": 1,
        "shift_date": "2026-11-20",
        "shift_type": "first",
        "briefing_summary": "Historical log on Shift A",
        "kpis": [{"kpi_name": "Throughput", "target_value": 100, "actual_value": 100, "measurement_direction": "higher_is_better"}]
    })

    client.post("/api/auth/logout")
    login_admin(client)

    # Find Shift A ID
    all_shifts = client.get("/api/admin/shifts").json()
    shift_a = next(s for s in all_shifts if s["shift_code"] == "A")

    # Attempt to permanently delete Shift A -> MUST BE BLOCKED!
    del_a = client.delete(f"/api/admin/shifts/{shift_a['id']}")
    assert del_a.status_code == 400
    assert "cannot be permanently deleted" in del_a.json()["detail"].lower()
    assert "deactivate this shift instead" in del_a.json()["detail"].lower()

    # Verify shift A is STILL in the database!
    after_shifts = client.get("/api/admin/shifts").json()
    assert any(s["shift_code"] == "A" for s in after_shifts)

    # Deactivating Shift A is permitted and preserves historical records
    deact_res = client.patch(f"/api/admin/shifts/{shift_a['id']}/status", json={"is_active": False})
    assert deact_res.status_code == 200


# -----------------------------------------------------------------------------
# FEATURE 6: MAIN DEPARTMENT DELETION WITH OPERATIONAL CASCADE
# -----------------------------------------------------------------------------
def test_main_department_deletion_operational_cascade(client, test_db):
    """Test Main Department Deletion:
    Cascades operational deactivation to child Sub-Departments AND assigned Supervisors,
    invalidating supervisor sessions, while PERMANENTLY PRESERVING all historical shift logs.
    """
    login_admin(client)

    # 1. Create Main Department: Logistics Fleet
    main_res = client.post("/api/admin/main-departments", json={
        "name": "Logistics Fleet Operations",
        "description": "Plant transport and logistics"
    })
    assert main_res.status_code == 201
    main_id = main_res.json()["id"]

    # 2. Create Sub-Departments: Inbound Receiving & Outbound Dispatch
    sub1_res = client.post("/api/admin/sub-departments", json={
        "main_department_id": main_id,
        "name": "Fleet Inbound Receiving",
    })
    sub2_res = client.post("/api/admin/sub-departments", json={
        "main_department_id": main_id,
        "name": "Fleet Outbound Dispatch",
    })
    sub1_id = sub1_res.json()["id"]
    sub2_id = sub2_res.json()["id"]

    # 3. Create 2 Supervisors assigned to Logistics Fleet
    sup1_res = client.post("/api/admin/supervisors", json={
        "username": "sup_fleet_lead",
        "full_name": "Fleet Supervisor One",
        "password": "Password123!Safe",
        "main_department_id": main_id,
    })
    sup2_res = client.post("/api/admin/supervisors", json={
        "username": "sup_dispatch_lead",
        "full_name": "Fleet Supervisor Two",
        "password": "Password123!Safe",
        "main_department_id": main_id,
    })
    sup1_id = sup1_res.json()["id"]
    sup2_id = sup2_res.json()["id"]

    # 4. Create Shift Log under Fleet Inbound
    client.post("/api/auth/logout")
    login_user(client, "sup_fleet_lead", "Password123!Safe")
    log_res = client.post("/api/shift-logs", json={
        "sub_department_id": sub1_id,
        "shift_date": "2026-11-24",
        "shift_type": "second",
        "briefing_summary": "Inbound receiving log for logistics cascade test",
        "kpis": [{
            "kpi_name": "Trucks Offloaded",
            "target_value": 20,
            "actual_value": 22,
            "measurement_direction": "higher_is_better"
        }]
    })
    assert log_res.status_code == 201
    log_id = log_res.json()["id"]

    # Verify Supervisor 2 can also log in
    client.post("/api/auth/logout")
    login_user(client, "sup_dispatch_lead", "Password123!Safe")

    # 5. Admin Deletes Main Department 'Logistics Fleet Operations'
    client.post("/api/auth/logout")
    login_admin(client)
    del_main = client.delete(f"/api/admin/main-departments/{main_id}")
    assert del_main.status_code == 200
    assert "preserved" in del_main.json()["message"].lower()

    # 6. VERIFY OPERATIONAL CASCADE:
    # A. Main department is deactivated
    all_mains = client.get("/api/departments/main-departments").json()
    assert not any(m["id"] == main_id for m in all_mains), "Main department should be removed from active list"

    # B. Sub-departments are deactivated
    all_subs = client.get("/api/departments/sub-departments").json()
    assert not any(s["id"] == sub1_id for s in all_subs), "Sub-dept 1 should be removed from active list"
    assert not any(s["id"] == sub2_id for s in all_subs), "Sub-dept 2 should be removed from active list"

    # C. Both Supervisors are deactivated and removed from active operations
    client.post("/api/auth/logout")
    failed_login1 = client.post("/api/auth/login", json={"username": "sup_fleet_lead", "password": "Password123!Safe"})
    assert failed_login1.status_code in (401, 403), "Supervisor 1 should be blocked from logging in"

    failed_login2 = client.post("/api/auth/login", json={"username": "sup_dispatch_lead", "password": "Password123!Safe"})
    assert failed_login2.status_code in (401, 403), "Supervisor 2 should be blocked from logging in"

    # D. HISTORICAL BUSINESS RECORDS ARE 100% PRESERVED
    login_admin(client)
    detail_res = client.get(f"/api/shift-logs/{log_id}")
    assert detail_res.status_code == 200
    log_data = detail_res.json()
    assert log_data["id"] == log_id
    assert log_data["supervisor_username"] == "sup_fleet_lead"
    assert log_data["supervisor_name"] == "Fleet Supervisor One"
    assert log_data["sub_department_name"] == "Fleet Inbound Receiving"
    assert len(log_data["kpis"]) == 1
    assert log_data["kpis"][0]["kpi_name"] == "Trucks Offloaded"
    assert log_data["kpis"][0]["actual_value"] == 22.0
