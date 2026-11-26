"""Automated Tests for Bosch Dark HTML Email Template & EML Download Endpoint"""
from email import policy
from email.parser import BytesParser
from pathlib import Path

from backend.tests.test_update_pdf_requirements import (
    login_admin,
    login_user,
    client,
    test_db,
    clean_rate_limiter,
)


def _extract_parts(msg):
    """Extracts plain-text, HTML, and inline image parts from a parsed EmailMessage."""
    plain_parts = []
    html_parts = []
    image_parts = []
    for part in msg.walk():
        ctype = part.get_content_type()
        if ctype == "text/plain":
            plain_parts.append(part.get_content())
        elif ctype == "text/html":
            html_parts.append(part.get_content())
        elif ctype.startswith("image/"):
            image_parts.append(part)
    return plain_parts, html_parts, image_parts


def test_eml_generation_and_dark_bosch_structure(client, test_db):
    """Verifies EML download returns valid MIME structure and exact dark charcoal Bosch HTML."""
    login_admin(client)
    client.post("/api/admin/supervisors", json={
        "username": "sup_eml_1",
        "full_name": "EML Test Supervisor",
        "password": "Password123!Safe",
        "main_department_id": 1,
    })
    client.post("/api/auth/logout")
    login_user(client, "sup_eml_1", "Password123!Safe")

    log_res = client.post("/api/shift-logs", json={
        "sub_department_id": 1,
        "shift_date": "2026-11-26",
        "shift_type": "first",
        "briefing_summary": "Line temperature 85°C — Müller checked safety guard • OK",
        "kpis": [
            {
                "kpi_name": "On-Time Dispatch",
                "target_value": 98.0,
                "actual_value": 99.5,
                "measurement_direction": "higher_is_better",
            }
        ],
    })
    assert log_res.status_code == 201, log_res.text
    log_id = log_res.json()["id"]

    sample_png_b64 = (
        "data:image/png;base64,"
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
    )

    res = client.post(
        f"/api/shift-logs/{log_id}/email-eml",
        json={
            "logo_png_base64": sample_png_b64,
            "to": ["lead1@bosch.com", "lead2@bosch.com"],
            "cc": ["manager@bosch.com\r\nBcc: attacker@evil.com"],
        },
    )
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("message/rfc822")
    disposition = res.headers["content-disposition"]
    assert "attachment;" in disposition
    assert 'filename="ShiftLog_' in disposition
    assert disposition.endswith('.eml"')
    assert ".." not in disposition

    msg = BytesParser(policy=policy.default).parsebytes(res.content)
    assert msg["X-Unsent"] == "1"
    assert msg["MIME-Version"] == "1.0"
    assert "lead1@bosch.com" in msg["To"]
    assert "lead2@bosch.com" in msg["To"]
    assert "manager@bosch.com" in msg["Cc"]
    assert msg["Bcc"] is None

    subject = str(msg["Subject"])
    assert "Assembly Line 1" in subject
    assert "2026-11-26" in subject
    assert "ACHIEVED" in subject

    plain_parts, html_parts, image_parts = _extract_parts(msg)
    assert len(plain_parts) == 1
    assert len(html_parts) == 1
    assert len(image_parts) == 1
    assert image_parts[0]["Content-ID"] == "<bosch_logo>"

    html_body = html_parts[0]
    assert "cid:bosch_logo" in html_body
    assert "On-Time Dispatch" in html_body
    assert "98.0" in html_body
    assert "99.5" in html_body
    assert "85°C" in html_body
    assert "Müller" in html_body
    assert "Main Assembly" in html_body
    assert "KPI #1" in html_body
    for color in ("#121214", "#1C1C1E", "#18181B", "#26262A", "#38383D", "#E20015", "#00884A"):
        assert color in html_body
    for bad in ("#0369a1", "#0284c7", "#162a45", "#bae6fd", "#38bdf8", "#eff6ff", "#eef2f6", "contenteditable"):
        assert bad not in html_body.lower()


def test_eml_optional_recipients_and_failure_card(client, test_db):
    """Verifies EML works when To/Cc and logo are omitted and renders Not Achieved KPI details."""
    login_admin(client)
    client.post("/api/admin/supervisors", json={
        "username": "sup_eml_2",
        "full_name": "EML Supervisor 2",
        "password": "Password123!Safe",
        "main_department_id": 1,
    })
    client.post("/api/auth/logout")
    login_user(client, "sup_eml_2", "Password123!Safe")

    log_res = client.post("/api/shift-logs", json={
        "sub_department_id": 1,
        "shift_date": "2026-11-26",
        "shift_type": "second",
        "briefing_summary": "Standard second shift run",
        "kpis": [{
            "kpi_name": "Scrap Rate",
            "target_value": 2.0,
            "actual_value": 3.5,
            "measurement_direction": "lower_is_better",
            "reason_not_achieved": "1. Sensor drift\n2. Conveyor jam\n3. Operator delay",
            "corrective_action": "Recalibrated sensor",
            "responsible_person": "Operator B",
            "target_completion_date": "2026-11-27",
        }],
    })
    assert log_res.status_code == 201
    log_id = log_res.json()["id"]

    res = client.post(f"/api/shift-logs/{log_id}/email-eml", json={})
    assert res.status_code == 200
    msg = BytesParser(policy=policy.default).parsebytes(res.content)
    assert msg["To"] is None
    assert msg["Cc"] is None
    assert "NOT ACHIEVED" in str(msg["Subject"])
    plain_parts, html_parts, _ = _extract_parts(msg)
    assert len(plain_parts) == 1
    assert len(html_parts) == 1
    assert "1. Sensor drift<br/>2. Conveyor jam<br/>3. Operator delay" in html_parts[0]
    assert "1. Sensor drift\n   2. Conveyor jam\n   3. Operator delay" in plain_parts[0]
    assert "Recalibrated sensor" in html_parts[0]


def test_eml_unauthorized_and_not_found(client, test_db):
    """Verifies 401/403/404 enforcement and zero permanent .eml files on disk."""
    unauth_res = client.post("/api/shift-logs/1/email-eml", json={})
    assert unauth_res.status_code == 401

    login_admin(client)
    client.post("/api/admin/supervisors", json={
        "username": "sup_dept1_eml",
        "full_name": "Dept 1 Sup",
        "password": "Password123!Safe",
        "main_department_id": 1,
    })
    client.post("/api/admin/supervisors", json={
        "username": "sup_dept2_eml",
        "full_name": "Dept 2 Sup",
        "password": "Password123!Safe",
        "main_department_id": 2,
    })
    client.post("/api/auth/logout")

    login_user(client, "sup_dept1_eml", "Password123!Safe")
    log_res = client.post("/api/shift-logs", json={
        "sub_department_id": 1,
        "shift_date": "2026-11-26",
        "shift_type": "third",
        "briefing_summary": "Dept 1 log",
        "kpis": [{
            "kpi_name": "Output",
            "target_value": 100.0,
            "actual_value": 100.0,
            "measurement_direction": "higher_is_better",
        }],
    })
    assert log_res.status_code == 201
    log_id = log_res.json()["id"]
    client.post("/api/auth/logout")

    login_user(client, "sup_dept2_eml", "Password123!Safe")
    forbidden_res = client.post(f"/api/shift-logs/{log_id}/email-eml", json={})
    assert forbidden_res.status_code == 403

    not_found_res = client.post("/api/shift-logs/999999/email-eml", json={})
    assert not_found_res.status_code == 404

    assert len(list(Path(".").glob("*.eml"))) == 0
    assert len(list(Path("backend").rglob("*.eml"))) == 0
