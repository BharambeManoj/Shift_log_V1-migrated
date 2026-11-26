"""Shift Log Domain Service

Enforces business rules for shift log creation, sub-department permissions,
KPI calculation and persistence, admin editing before acknowledgement,
acknowledgement locking point, and audit trail preservation.
"""
import base64
import re
from datetime import datetime, timezone
from email.header import Header
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from fastapi import HTTPException, status

from ..config import settings
from .email_template import build_bosch_shift_email
from ..database.connection import get_db_connection, get_db_transaction
from ..repositories.shift_log_repo import ShiftLogRepository
from ..repositories.department_repo import DepartmentRepository
from ..repositories.audit_repo import AuditRepository
from ..schemas.shift_log import (
    ShiftLogCreate,
    ShiftLogUpdate,
    ShiftLogDetailResponse,
    ShiftLogListResponse,
    ShiftLogListItem,
    ShiftTaskItem,
    KpiItem,
    HandoverPendingItem,
    AdminCommentItem,
    HandoverAcknowledgementItem,
    calculate_kpi_outcome,
    TodayShiftKpiItem,
    TodayShiftRecordItem,
    TodayShiftPerformanceSummary,
    TodayShiftCard,
    TodayShiftsResponse,
)


class ShiftService:
    @staticmethod
    def create_shift_log(
        data: ShiftLogCreate,
        supervisor: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> ShiftLogDetailResponse:
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        # Determine effective department/sub-department IDs
        target_sub_dept_id = data.sub_department_id or data.department_id
        target_dept_id = data.department_id or data.sub_department_id

        with get_db_connection(db_path) as conn:
            # Check supervisor department authorization
            if supervisor["role"] == "supervisor":
                sup_main_dept = supervisor.get("main_department_id") or supervisor.get("department_id")
                sub_row = DepartmentRepository.get_sub_department_by_id(conn, target_sub_dept_id)
                if sub_row:
                    if sub_row["main_department_id"] != sup_main_dept:
                        raise HTTPException(
                            status_code=status.HTTP_403_FORBIDDEN,
                            detail="Access denied: You can only create shift logs for sub-departments belonging to your assigned Main Department.",
                        )
                elif supervisor.get("department_id") and target_dept_id != supervisor["department_id"]:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Access denied: You can only create shift logs for your assigned department.",
                    )

            # Ensure target_dept_id is valid in the departments table (satisfies FK constraint)
            resolved_dept_id = data.department_id
            if not resolved_dept_id and target_sub_dept_id:
                sub_row = DepartmentRepository.get_sub_department_by_id(conn, target_sub_dept_id)
                if sub_row:
                    resolved_dept_id = sub_row["main_department_id"]

            if resolved_dept_id:
                dept_check = DepartmentRepository.get_by_id(conn, resolved_dept_id)
                if not dept_check:
                    fallback = conn.execute("SELECT id FROM departments ORDER BY id ASC LIMIT 1;").fetchone()
                    resolved_dept_id = (fallback["id"] if isinstance(fallback, dict) else fallback[0]) if fallback else 1
            else:
                fallback = conn.execute("SELECT id FROM departments ORDER BY id ASC LIMIT 1;").fetchone()
                resolved_dept_id = (fallback["id"] if isinstance(fallback, dict) else fallback[0]) if fallback else 1

            target_dept_id = resolved_dept_id

        handover_status = "pending"

        with get_db_transaction(db_path) as conn:
            existing_shift = ShiftLogRepository.get_by_dept_date_shift(
                conn,
                department_id=target_dept_id,
                sub_department_id=target_sub_dept_id,
                shift_date=data.shift_date,
                shift_type=data.shift_type,
            )
            if existing_shift:
                display_existing_id = existing_shift["log_id"] or f"#{existing_shift['id']}"
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"A shift log for {data.shift_type.capitalize()} Shift on {data.shift_date} "
                        f"already exists for this department (Log {display_existing_id}). "
                        f"Cannot create a duplicate shift log — please edit the existing shift log instead."
                    ),
                )

            # Map shift_id
            shift_id = data.shift_id
            if not shift_id and data.shift_type:
                shift_code = {"first": "A", "second": "B", "third": "C"}.get(data.shift_type)
                if shift_code:
                    sh_row = DepartmentRepository.get_shift_by_code(conn, shift_code)
                    if sh_row:
                        shift_id = sh_row["id"]

            row_id = ShiftLogRepository.create(
                conn,
                department_id=target_dept_id,
                sub_department_id=target_sub_dept_id,
                shift_id=shift_id,
                shift_date=data.shift_date,
                shift_type=data.shift_type,
                supervisor_id=supervisor["id"],
                task_description=data.task_description,
                target_description=data.target_description,
                briefing_summary=data.briefing_summary,
                target_outcome=data.target_outcome,
                reason_not_achieved=data.reason_not_achieved,
                responsible_person=data.responsible_person,
                next_shift_instructions=data.next_shift_instructions,
                handover_status=handover_status,
                timestamp=now_utc,
                acknowledge_to_supervisor_id=data.acknowledge_to_supervisor_id,
            )

            # Save KPI items
            kpi_items = data.kpis or data.tasks or []
            ShiftLogRepository.replace_tasks_for_log(
                conn,
                shift_log_id=row_id,
                tasks=kpi_items,
                timestamp=now_utc,
            )

            # Prior shift acknowledgement
            if data.acknowledge_prior_log_id:
                prior_log = ShiftLogRepository.get_by_id(conn, data.acknowledge_prior_log_id)
                if prior_log:
                    ShiftLogRepository.mark_as_acknowledged(
                        conn=conn,
                        source_shift_log_id=data.acknowledge_prior_log_id,
                        supervisor_id=supervisor["id"],
                        notes=data.acknowledgement_notes,
                        timestamp=now_utc,
                        acknowledging_shift_log_id=row_id,
                    )
                    AuditRepository.log(
                        conn,
                        entity_type="handover",
                        entity_id=data.acknowledge_prior_log_id,
                        action="ACKNOWLEDGE",
                        actor_user_id=supervisor["id"],
                        actor_username=supervisor["username"],
                        ip_address=ip_address or "127.0.0.1",
                        previous_state={"handover_status": prior_log["handover_status"]},
                        new_state={
                            "handover_status": "acknowledged",
                            "acknowledged_by_supervisor_id": supervisor["id"],
                            "acknowledging_shift_log_id": row_id,
                            "notes": data.acknowledgement_notes,
                        },
                        timestamp=now_utc,
                    )

            # Audit record
            AuditRepository.log(
                conn,
                entity_type="shift_log",
                entity_id=row_id,
                action="CREATE",
                actor_user_id=supervisor["id"],
                actor_username=supervisor["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state=None,
                new_state={
                    "department_id": target_dept_id,
                    "sub_department_id": target_sub_dept_id,
                    "shift_date": data.shift_date,
                    "shift_type": data.shift_type,
                    "target_outcome": data.target_outcome,
                    "briefing_summary": data.briefing_summary,
                },
                timestamp=now_utc,
            )

        return ShiftService.get_shift_log_detail(row_id, supervisor, db_path=db_path)

    @staticmethod
    def get_shift_log_detail(
        log_id: int,
        current_user: Dict[str, Any],
        db_path: Optional[str] = None,
    ) -> ShiftLogDetailResponse:
        with get_db_connection(db_path) as conn:
            row = ShiftLogRepository.get_by_id(conn, log_id)
            if not row:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Shift log with ID {log_id} was not found.",
                )

            # Department isolation for supervisors
            if current_user["role"] == "supervisor":
                sup_main = current_user.get("main_department_id") or current_user.get("department_id")
                log_main = row.get("main_department_id") or row.get("department_id")
                if sup_main and log_main and sup_main != log_main:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Access denied: You do not have permission to view logs from other departments.",
                    )

            tasks_rows = ShiftLogRepository.get_tasks_for_log(conn, log_id)
            comments_rows = ShiftLogRepository.get_comments_for_log(conn, log_id)
            ack_rows = ShiftLogRepository.get_acknowledgements_for_log(conn, log_id)

            task_items = []
            kpi_items = []
            for t in tasks_rows:
                task_items.append(ShiftTaskItem(
                    id=t["id"],
                    shift_log_id=t["shift_log_id"],
                    task_order=t["task_order"],
                    task_description=t["task_description"],
                    target_description=t["target_description"],
                    target_outcome=t["target_outcome"],
                    reason_not_achieved=t["reason_not_achieved"],
                    responsible_person=t["responsible_person"],
                    next_shift_instructions=t["next_shift_instructions"],
                    created_at=t["created_at"],
                    updated_at=t["updated_at"],
                ))
                kpi_name = t.get("kpi_name") or t["task_description"]
                direction = t.get("measurement_direction") or "higher_is_better"
                target_val = float(t["target_value"]) if t.get("target_value") is not None else 100.0
                actual_val = float(t["actual_value"]) if t.get("actual_value") is not None else (100.0 if t["target_outcome"] == "achieved" else 50.0)
                kpi_items.append(KpiItem(
                    id=t["id"],
                    shift_log_id=t["shift_log_id"],
                    task_order=t["task_order"],
                    kpi_name=kpi_name,
                    target_value=target_val,
                    actual_value=actual_val,
                    measurement_direction=direction,
                    target_outcome=t["target_outcome"],
                    reason_not_achieved=t.get("reason_not_achieved"),
                    corrective_action=t.get("corrective_action") or t.get("next_shift_instructions"),
                    responsible_person=t.get("responsible_person"),
                    target_completion_date=t.get("target_completion_date") or "Next Shift",
                    next_shift_instructions=t.get("next_shift_instructions"),
                    task_description=t["task_description"],
                    target_description=t["target_description"],
                    created_at=t.get("created_at"),
                    updated_at=t.get("updated_at"),
                ))

            comment_items = [
                AdminCommentItem(
                    id=c["id"],
                    admin_id=c["admin_id"],
                    admin_username=c["admin_username"],
                    admin_name=c["admin_name"],
                    comment_text=c["comment_text"],
                    created_at=c["created_at"],
                )
                for c in comments_rows
            ]

            ack_items = [
                HandoverAcknowledgementItem(
                    id=a["id"],
                    source_shift_log_id=a["source_shift_log_id"],
                    acknowledging_shift_log_id=a["acknowledging_shift_log_id"],
                    acknowledged_by_supervisor_id=a["acknowledged_by_supervisor_id"],
                    supervisor_name=a["supervisor_name"],
                    acknowledged_at=a["acknowledged_at"],
                    acknowledgement_notes=a["acknowledgement_notes"],
                )
                for a in ack_rows
            ]

            return ShiftLogDetailResponse(
                id=row["id"],
                log_id=row["log_id"],
                department_id=row["department_id"],
                department_name=row.get("department_name") or "",
                department_code=row.get("department_code"),
                sub_department_id=row.get("sub_department_id"),
                sub_department_name=row.get("sub_department_name"),
                main_department_id=row.get("main_department_id"),
                main_department_name=row.get("main_department_name"),
                shift_id=row.get("shift_id"),
                shift_name=row.get("shift_name"),
                shift_code=row.get("shift_code"),
                shift_date=row["shift_date"],
                shift_type=row["shift_type"],
                supervisor_id=row["supervisor_id"],
                supervisor_username=row["supervisor_username"],
                supervisor_name=row["supervisor_name"],
                task_description=row["task_description"],
                target_description=row["target_description"],
                briefing_summary=row["briefing_summary"],
                target_outcome=row["target_outcome"],
                reason_not_achieved=row["reason_not_achieved"],
                responsible_person=row["responsible_person"],
                next_shift_instructions=row["next_shift_instructions"],
                handover_status=row["handover_status"],
                acknowledge_to_supervisor_id=row["acknowledge_to_supervisor_id"],
                acknowledge_to_name=row["acknowledge_to_name"],
                acknowledged_by_supervisor_id=row["acknowledged_by_supervisor_id"],
                acknowledged_by_name=row["acknowledged_by_name"],
                acknowledged_at=row["acknowledged_at"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
                tasks=task_items,
                kpis=kpi_items,
                comments=comment_items,
                acknowledgements=ack_items,
            )

    @staticmethod
    def list_shift_logs(
        current_user: Dict[str, Any],
        department_id: Optional[int] = None,
        sub_department_id: Optional[int] = None,
        shift_date: Optional[str] = None,
        before_date: Optional[str] = None,
        shift_type: Optional[str] = None,
        target_outcome: Optional[str] = None,
        supervisor_id: Optional[int] = None,
        page: int = 1,
        page_size: int = 20,
        db_path: Optional[str] = None,
    ) -> ShiftLogListResponse:
        page = max(1, page)
        page_size = min(max(1, page_size), 100)
        offset = (page - 1) * page_size

        # Supervisors are isolated to their Main Department
        enforced_dept_id = department_id
        if current_user["role"] == "supervisor":
            enforced_dept_id = current_user.get("main_department_id") or current_user.get("department_id")

        with get_db_connection(db_path) as conn:
            total_items = ShiftLogRepository.count_logs(
                conn,
                department_id=enforced_dept_id,
                sub_department_id=sub_department_id,
                shift_date=shift_date,
                before_date=before_date,
                shift_type=shift_type,
                target_outcome=target_outcome,
                supervisor_id=supervisor_id,
            )

            rows = ShiftLogRepository.list_logs(
                conn,
                department_id=enforced_dept_id,
                sub_department_id=sub_department_id,
                shift_date=shift_date,
                before_date=before_date,
                shift_type=shift_type,
                target_outcome=target_outcome,
                supervisor_id=supervisor_id,
                limit=page_size,
                offset=offset,
            )

            items = []
            for r in rows:
                # Load KPI details for each shift log
                kpi_rows = ShiftLogRepository.get_tasks_for_log(conn, r["id"])
                kpis = [
                    KpiItem(
                        id=k["id"],
                        shift_log_id=k["shift_log_id"],
                        task_order=k["task_order"],
                        kpi_name=k.get("kpi_name") or k["task_description"],
                        target_value=float(k["target_value"]) if k.get("target_value") is not None else 100.0,
                        actual_value=float(k["actual_value"]) if k.get("actual_value") is not None else (100.0 if k["target_outcome"] == "achieved" else 50.0),
                        measurement_direction=k.get("measurement_direction") or "higher_is_better",
                        target_outcome=k["target_outcome"],
                        reason_not_achieved=k.get("reason_not_achieved"),
                        corrective_action=k.get("corrective_action") or k.get("next_shift_instructions"),
                        responsible_person=k.get("responsible_person"),
                        target_completion_date=k.get("target_completion_date") or "Next Shift",
                        next_shift_instructions=k.get("next_shift_instructions"),
                        task_description=k["task_description"],
                        target_description=k["target_description"],
                    )
                    for k in kpi_rows
                ]

                items.append(
                    ShiftLogListItem(
                        id=r["id"],
                        log_id=r["log_id"],
                        department_id=r["department_id"],
                        department_name=r.get("department_name") or "",
                        department_code=r.get("department_code"),
                        sub_department_id=r.get("sub_department_id"),
                        sub_department_name=r.get("sub_department_name"),
                        main_department_id=r.get("main_department_id"),
                        main_department_name=r.get("main_department_name"),
                        shift_id=r.get("shift_id"),
                        shift_name=r.get("shift_name"),
                        shift_code=r.get("shift_code"),
                        shift_date=r["shift_date"],
                        shift_type=r["shift_type"],
                        supervisor_id=r["supervisor_id"],
                        supervisor_name=r["supervisor_name"],
                        task_description=r["task_description"],
                        target_description=r["target_description"],
                        target_outcome=r["target_outcome"],
                        handover_status=r["handover_status"],
                        acknowledge_to_supervisor_id=r["acknowledge_to_supervisor_id"],
                        acknowledge_to_name=r["acknowledge_to_name"],
                        acknowledged_by_supervisor_id=r["acknowledged_by_supervisor_id"],
                        acknowledged_by_name=r["acknowledged_by_name"],
                        acknowledged_at=r["acknowledged_at"],
                        task_count=r["task_count"],
                        kpis=kpis,
                        created_at=r["created_at"],
                    )
                )

        total_pages = (total_items + page_size - 1) // page_size if total_items > 0 else 1
        return ShiftLogListResponse(
            items=items,
            total=total_items,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    @staticmethod
    def update_shift_log(
        log_id: int,
        data: ShiftLogUpdate,
        current_user: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> ShiftLogDetailResponse:
        """Updates an existing shift log before acknowledgement.
        
        Enforces Phase 6: Admin can edit before acknowledgement.
        Once acknowledged, the log is locked against both Admin and Supervisor modification.
        """
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        with get_db_transaction(db_path) as conn:
            existing = ShiftLogRepository.get_by_id(conn, log_id)
            if not existing:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Shift log with ID {log_id} was not found.",
                )

            # Acknowledgement acts as the locking point (Phase 6)
            if existing["handover_status"] == "acknowledged":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot edit this shift log: It has already been acknowledged and is locked against modification.",
                )

            # Department permission for supervisors
            if current_user["role"] != "admin":
                sup_main = current_user.get("main_department_id") or current_user.get("department_id")
                log_main = existing.get("main_department_id") or existing.get("department_id")
                if sup_main and log_main and sup_main != log_main:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Access denied: You can only edit shift logs belonging to your assigned department.",
                    )

            new_handover_status = "pending"
            ShiftLogRepository.update(
                conn,
                log_id=log_id,
                task_description=data.task_description,
                target_description=data.target_description,
                briefing_summary=data.briefing_summary,
                target_outcome=data.target_outcome,
                reason_not_achieved=data.reason_not_achieved,
                responsible_person=data.responsible_person,
                next_shift_instructions=data.next_shift_instructions,
                handover_status=new_handover_status,
                timestamp=now_utc,
                acknowledge_to_supervisor_id=data.acknowledge_to_supervisor_id,
            )

            # Replace tasks/KPIs
            kpi_items = data.kpis or data.tasks or []
            ShiftLogRepository.replace_tasks_for_log(
                conn,
                shift_log_id=log_id,
                tasks=kpi_items,
                timestamp=now_utc,
            )

            # Audit record
            AuditRepository.log(
                conn,
                entity_type="shift_log",
                entity_id=log_id,
                action="UPDATE",
                actor_user_id=current_user["id"],
                actor_username=current_user["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state={
                    "briefing_summary": existing["briefing_summary"],
                    "target_outcome": existing["target_outcome"],
                },
                new_state={
                    "briefing_summary": data.briefing_summary,
                    "target_outcome": data.target_outcome,
                },
                timestamp=now_utc,
            )

        return ShiftService.get_shift_log_detail(log_id, current_user, db_path=db_path)

    @staticmethod
    def acknowledge_handover_standalone(
        source_log_id: int,
        acknowledging_log_id: Optional[int],
        notes: Optional[str],
        supervisor: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> None:
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        with get_db_transaction(db_path) as conn:
            source_log = ShiftLogRepository.get_by_id(conn, source_log_id)
            if not source_log:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source shift log not found.")

            if supervisor["role"] == "supervisor":
                sup_main = supervisor.get("main_department_id") or supervisor.get("department_id")
                log_main = source_log.get("main_department_id") or source_log.get("department_id")
                if sup_main and log_main and sup_main != log_main:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Access denied: Cannot acknowledge shift logs across departments.",
                    )

            ShiftLogRepository.mark_as_acknowledged(
                conn=conn,
                source_shift_log_id=source_log_id,
                supervisor_id=supervisor["id"],
                notes=notes,
                timestamp=now_utc,
                acknowledging_shift_log_id=acknowledging_log_id,
            )

            AuditRepository.log(
                conn,
                entity_type="handover",
                entity_id=source_log_id,
                action="ACKNOWLEDGE",
                actor_user_id=supervisor["id"],
                actor_username=supervisor["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state={"handover_status": source_log["handover_status"]},
                new_state={
                    "handover_status": "acknowledged",
                    "acknowledged_by_supervisor_id": supervisor["id"],
                    "acknowledging_shift_log_id": acknowledging_log_id,
                    "notes": notes,
                },
                timestamp=now_utc,
            )

    @staticmethod
    def get_pending_handovers(
        department_id: int,
        db_path: Optional[str] = None,
    ) -> List[HandoverPendingItem]:
        with get_db_connection(db_path) as conn:
            rows = ShiftLogRepository.get_pending_handovers_for_dept(conn, department_id)
            result = []
            for r in rows:
                kpi_rows = ShiftLogRepository.get_tasks_for_log(conn, r["id"])
                kpis = [
                    KpiItem(
                        id=k["id"],
                        shift_log_id=k["shift_log_id"],
                        task_order=k["task_order"],
                        kpi_name=k.get("kpi_name") or k["task_description"],
                        target_value=float(k["target_value"]) if k.get("target_value") is not None else 100.0,
                        actual_value=float(k["actual_value"]) if k.get("actual_value") is not None else (100.0 if k["target_outcome"] == "achieved" else 50.0),
                        measurement_direction=k.get("measurement_direction") or "higher_is_better",
                        target_outcome=k["target_outcome"],
                        reason_not_achieved=k.get("reason_not_achieved"),
                        corrective_action=k.get("corrective_action") or k.get("next_shift_instructions"),
                        responsible_person=k.get("responsible_person"),
                        target_completion_date=k.get("target_completion_date") or "Next Shift",
                        next_shift_instructions=k.get("next_shift_instructions"),
                    )
                    for k in kpi_rows
                ]
                result.append(
                    HandoverPendingItem(
                        id=r["id"],
                        log_id=r["log_id"],
                        department_id=r["department_id"],
                        department_name=r.get("department_name") or "",
                        department_code=r.get("department_code"),
                        sub_department_id=r.get("sub_department_id"),
                        sub_department_name=r.get("sub_department_name"),
                        shift_date=r["shift_date"],
                        shift_type=r["shift_type"],
                        supervisor_id=r["supervisor_id"],
                        supervisor_name=r["supervisor_name"],
                        task_description=r["task_description"],
                        target_description=r["target_description"],
                        reason_not_achieved=r["reason_not_achieved"],
                        responsible_person=r["responsible_person"],
                        next_shift_instructions=r["next_shift_instructions"],
                        kpis=kpis,
                        created_at=r["created_at"],
                    )
                )
            return result

    @staticmethod
    def get_my_pending_notifications(
        supervisor_id: int,
        db_path: Optional[str] = None,
    ) -> dict:
        """Returns pending handover shift logs assigned to the logged-in supervisor."""
        with get_db_connection(db_path) as conn:
            rows = ShiftLogRepository.get_pending_notifications_for_supervisor(conn, supervisor_id)
            items = [
                {
                    "id": r["id"],
                    "log_id": r.get("log_id") or f"#{r['id']}",
                    "shift_date": str(r["shift_date"]),
                    "shift_type": r["shift_type"],
                    "supervisor_name": r["supervisor_name"],
                    "department_name": r.get("department_name") or "",
                    "sub_department_name": r.get("sub_department_name") or "",
                    "target_outcome": r.get("target_outcome") or "achieved",
                    "briefing_summary": r.get("briefing_summary") or "",
                    "created_at": str(r.get("created_at") or ""),
                }
                for r in rows
            ]
            return {"count": len(items), "items": items}

    # -------------------------------------------------------------------------
    # Today's Shift Logs (3 Fixed Cards: First Shift A, Second Shift B, Third Shift C)
    # -------------------------------------------------------------------------
    @staticmethod
    def get_today_shifts(
        current_user: Dict[str, Any],
        target_date: Optional[str] = None,
        main_department_id: Optional[int] = None,
        sub_department_id: Optional[int] = None,
        supervisor_id: Optional[int] = None,
        target_outcome: Optional[str] = None,
        search: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> TodayShiftsResponse:
        tz_name = getattr(settings, "APP_TIMEZONE", "UTC")
        if not target_date:
            try:
                from zoneinfo import ZoneInfo
                tz = ZoneInfo(tz_name)
                shift_date = datetime.now(tz).strftime("%Y-%m-%d")
            except Exception:
                shift_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        else:
            shift_date = target_date

        with get_db_connection(db_path) as conn:
            # Fetch configured shifts from database
            db_shifts = DepartmentRepository.list_shifts(conn, active_only=False)
            shifts_by_code = {s["shift_code"].upper(): s for s in db_shifts}

            # Exactly THREE main cards: First Shift (A), Second Shift (B), Third Shift (C)
            target_shift_configs = [
                ("first", "A", "First Shift (A)", "06:00", "14:00"),
                ("second", "B", "Second Shift (B)", "14:00", "22:00"),
                ("third", "C", "Third Shift (C)", "22:00", "06:00"),
            ]

            cards: List[TodayShiftCard] = []

            for shift_type, code, default_name, default_start, default_end in target_shift_configs:
                db_shift = shifts_by_code.get(code)
                s_name = db_shift["shift_name"] if db_shift else default_name
                # Ensure Shift Code suffix is shown if not already present
                if f"({code})" not in s_name:
                    s_name = f"{s_name} ({code})"
                s_code = code
                s_start = db_shift["start_time"] if db_shift else default_start
                s_end = db_shift["end_time"] if db_shift else default_end
                s_id = db_shift["id"] if db_shift else None

                # Query logs for today with supervisor department isolation and filters
                where_clauses = ["sl.shift_date = ?", "(sl.shift_type = ? OR (sh.shift_code = ?))"]
                params = [shift_date, shift_type, code]

                if current_user.get("role") == "supervisor":
                    sup_main = current_user.get("main_department_id") or current_user.get("department_id")
                    if sup_main:
                        where_clauses.append(
                            "(sd.main_department_id = ? OR sl.department_id = ? OR sl.sub_department_id IN (SELECT id FROM sub_departments WHERE main_department_id = ?))"
                        )
                        params.extend([sup_main, sup_main, sup_main])

                if main_department_id:
                    where_clauses.append("(sd.main_department_id = ? OR sl.department_id = ?)")
                    params.extend([main_department_id, main_department_id])

                if sub_department_id:
                    where_clauses.append("sl.sub_department_id = ?")
                    params.append(sub_department_id)

                if supervisor_id:
                    where_clauses.append("sl.supervisor_id = ?")
                    params.append(supervisor_id)

                if target_outcome:
                    where_clauses.append("sl.target_outcome = ?")
                    params.append(target_outcome)

                if search and search.strip():
                    kw = f"%{search.strip()}%"
                    where_clauses.append(
                        "(u.full_name LIKE ? OR u.username LIKE ? OR sl.briefing_summary LIKE ? OR sl.responsible_person LIKE ? OR sl.task_description LIKE ? OR sd.name LIKE ?)"
                    )
                    params.extend([kw, kw, kw, kw, kw, kw])

                where_sql = " AND ".join(where_clauses)
                query = f"""
                    SELECT sl.id, sl.log_id, sl.department_id, sl.sub_department_id, sl.shift_id,
                           sl.shift_date, sl.shift_type, sl.supervisor_id, sl.task_description, sl.target_description,
                           sl.briefing_summary, sl.target_outcome, sl.reason_not_achieved, sl.responsible_person,
                           sl.next_shift_instructions, sl.handover_status, sl.created_at,
                           sl.acknowledge_to_supervisor_id,
                           sl.acknowledged_by_supervisor_id,
                           sl.acknowledged_at,
                           d.name as department_name,
                           sd.name as sub_department_name,
                           md.id as main_department_id, md.name as main_department_name,
                           u.username as supervisor_username, u.full_name as supervisor_name,
                           u_ack.full_name as acknowledge_to_name,
                           COALESCE(
                               u_by.full_name,
                               (
                                   SELECT u_ha.full_name
                                   FROM handover_acknowledgements ha
                                   JOIN users u_ha ON ha.acknowledged_by_supervisor_id = u_ha.id
                                   WHERE ha.source_shift_log_id = sl.id
                                   ORDER BY ha.acknowledged_at DESC
                                   LIMIT 1
                               )
                           ) as acknowledged_by_name
                    FROM shift_logs sl
                    LEFT JOIN departments d ON sl.department_id = d.id
                    LEFT JOIN sub_departments sd ON sl.sub_department_id = sd.id
                    LEFT JOIN main_departments md ON sd.main_department_id = md.id
                    LEFT JOIN shifts sh ON (sl.shift_id = sh.id)
                    JOIN users u ON sl.supervisor_id = u.id
                    LEFT JOIN users u_ack ON sl.acknowledge_to_supervisor_id = u_ack.id
                    LEFT JOIN users u_by ON sl.acknowledged_by_supervisor_id = u_by.id
                    WHERE {where_sql}
                    ORDER BY sl.id ASC;
                """
                log_rows = conn.execute(query, tuple(params)).fetchall()

                records: List[TodayShiftRecordItem] = []
                card_kpis_count = 0
                card_achieved_count = 0
                card_unachieved_count = 0
                has_pending_handover = False
                has_acknowledged_handover = False

                for lr in log_rows:
                    lid = lr["id"]
                    task_rows = ShiftLogRepository.get_tasks_for_log(conn, lid)
                    kpi_items: List[TodayShiftKpiItem] = []
                    log_achieved = True

                    if task_rows:
                        for tr in task_rows:
                            t_val = tr.get("target_value") if tr.get("target_value") is not None else 100.0
                            a_val = tr.get("actual_value") if tr.get("actual_value") is not None else 0.0
                            direction = tr.get("measurement_direction") or "higher_is_better"
                            outcome = tr.get("target_outcome")
                            if not outcome or outcome not in ("achieved", "not_achieved"):
                                outcome = calculate_kpi_outcome(t_val, a_val, direction)

                            if outcome == "not_achieved":
                                log_achieved = False
                                card_unachieved_count += 1
                            else:
                                card_achieved_count += 1
                            card_kpis_count += 1

                            kpi_items.append(
                                TodayShiftKpiItem(
                                    id=tr.get("id"),
                                    kpi_name=tr.get("kpi_name") or tr.get("task_description") or "KPI",
                                    target_value=float(t_val),
                                    actual_value=float(a_val),
                                    measurement_direction=direction,
                                    outcome=outcome,
                                    reason_not_achieved=tr.get("reason_not_achieved"),
                                    corrective_action=tr.get("corrective_action"),
                                    target_completion_date=tr.get("target_completion_date"),
                                    responsible_person=tr.get("responsible_person"),
                                )
                            )
                    else:
                        outcome = lr.get("target_outcome") or "achieved"
                        if outcome == "not_achieved":
                            log_achieved = False
                            card_unachieved_count += 1
                        else:
                            card_achieved_count += 1
                        card_kpis_count += 1
                        kpi_items.append(
                            TodayShiftKpiItem(
                                kpi_name=lr.get("task_description") or "Shift Target",
                                target_value=100.0,
                                actual_value=100.0 if outcome == "achieved" else 50.0,
                                measurement_direction="higher_is_better",
                                outcome=outcome,
                                reason_not_achieved=lr.get("reason_not_achieved"),
                                corrective_action=lr.get("next_shift_instructions"),
                                responsible_person=lr.get("responsible_person"),
                            )
                        )

                    h_status = lr.get("handover_status") or "none"
                    if h_status == "pending":
                        has_pending_handover = True
                    elif h_status == "acknowledged":
                        has_acknowledged_handover = True

                    next_sup = lr.get("acknowledged_by_name") or lr.get("acknowledge_to_name")

                    records.append(
                        TodayShiftRecordItem(
                            id=lid,
                            log_id=lr.get("log_id") or f"#{lid}",
                            supervisor_id=lr["supervisor_id"],
                            supervisor_name=lr["supervisor_name"],
                            supervisor_username=lr.get("supervisor_username"),
                            sub_department_id=lr.get("sub_department_id"),
                            sub_department_name=lr.get("sub_department_name") or lr.get("department_name"),
                            main_department_id=lr.get("main_department_id"),
                            main_department_name=lr.get("main_department_name"),
                            department_id=lr.get("department_id"),
                            department_name=lr.get("department_name"),
                            responsible_person=lr.get("responsible_person"),
                            briefing_summary=lr.get("briefing_summary"),
                            target_outcome=lr.get("target_outcome"),
                            reason_not_achieved=lr.get("reason_not_achieved"),
                            next_shift_instructions=lr.get("next_shift_instructions"),
                            handover_status=h_status,
                            acknowledge_to_supervisor_id=lr.get("acknowledge_to_supervisor_id"),
                            acknowledge_to_name=lr.get("acknowledge_to_name"),
                            acknowledged_by_supervisor_id=lr.get("acknowledged_by_supervisor_id"),
                            acknowledged_by_name=lr.get("acknowledged_by_name"),
                            next_supervisor_name=next_sup,
                            kpis=kpi_items,
                            log_outcome="achieved" if log_achieved else "not_achieved",
                        )
                    )

                # Overall Outcome Calculation per rules:
                # All KPIs Achieved = Achieved. At least one KPI Not Achieved = Not Achieved. No KPI records = No Logs.
                if len(records) == 0:
                    overall_outcome = "No Logs"
                elif card_unachieved_count > 0:
                    overall_outcome = "Not Achieved"
                else:
                    overall_outcome = "Achieved"

                if has_pending_handover:
                    ack_status = "Pending"
                elif has_acknowledged_handover:
                    ack_status = "Acknowledged"
                else:
                    ack_status = "None"

                unique_next_sups = list(dict.fromkeys(r.next_supervisor_name for r in records if r.next_supervisor_name))
                summary_next_sup = ", ".join(unique_next_sups) if unique_next_sups else None

                perf_summary = TodayShiftPerformanceSummary(
                    total_kpis=card_kpis_count,
                    achieved_kpis=card_achieved_count,
                    unachieved_kpis=card_unachieved_count,
                    overall_outcome=overall_outcome,
                    total_logs=len(records),
                    acknowledgement_status=ack_status,
                    next_supervisor_name=summary_next_sup,
                )

                cards.append(
                    TodayShiftCard(
                        shift_name=s_name,
                        shift_code=s_code,
                        shift_type=shift_type,
                        shift_date=shift_date,
                        start_time=s_start,
                        end_time=s_end,
                        records=records,
                        performance_summary=perf_summary,
                    )
                )

            return TodayShiftsResponse(
                date=shift_date,
                timezone=tz_name,
                shifts=cards,
            )

    # -------------------------------------------------------------------------
    # Bosch Dark Outlook EML Generation
    # -------------------------------------------------------------------------
    @staticmethod
    def _sanitize_email_header(value: Optional[str]) -> str:
        """Strips CR/LF/NULL bytes to prevent MIME header injection."""
        if not value:
            return ""
        return re.sub(r"[\r\n\x00]+", " ", str(value)).strip()

    @staticmethod
    def generate_shift_log_eml(
        log_id: int,
        current_user: Dict[str, Any],
        logo_png_base64: Optional[str] = None,
        to_recipients: Optional[List[str]] = None,
        cc_recipients: Optional[List[str]] = None,
        from_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> Tuple[bytes, str]:
        """Generates a standards-compliant MIME .eml message in memory using the Bosch dark template."""
        log_detail = ShiftService.get_shift_log_detail(log_id, current_user, db_path=db_path)

        raw_png_bytes: Optional[bytes] = None
        logo_src: Optional[str] = None

        if logo_png_base64:
            clean_b64 = str(logo_png_base64).split(",")[-1].strip()
            try:
                raw_png_bytes = base64.b64decode(clean_b64, validate=True)
                logo_src = "cid:bosch_logo"
            except Exception:
                raw_png_bytes = None
                logo_src = None

        if not logo_src:
            project_root = Path(__file__).resolve().parents[3]
            svg_logo_path = project_root / "frontend" / "public" / "bosch-logo.svg"
            if svg_logo_path.exists():
                svg_b64 = base64.b64encode(svg_logo_path.read_bytes()).decode("ascii")
                logo_src = f"data:image/svg+xml;base64,{svg_b64}"

        email_data = build_bosch_shift_email(log_detail, logo_src=logo_src)

        alt_part = MIMEMultipart("alternative")
        alt_part.attach(MIMEText(email_data["plain_body"], "plain", "utf-8"))
        alt_part.attach(MIMEText(email_data["html_body"], "html", "utf-8"))

        if raw_png_bytes:
            root_msg = MIMEMultipart("related")
            root_msg.attach(alt_part)
            img_part = MIMEImage(raw_png_bytes, _subtype="png")
            img_part.add_header("Content-ID", "<bosch_logo>")
            img_part.add_header("Content-Disposition", "inline", filename="bosch-logo.png")
            root_msg.attach(img_part)
        else:
            root_msg = alt_part

        clean_subject = ShiftService._sanitize_email_header(email_data["subject"])
        root_msg["Subject"] = Header(clean_subject, "utf-8")
        root_msg["MIME-Version"] = "1.0"
        root_msg["X-Unsent"] = "1"

        if from_address:
            clean_from = ShiftService._sanitize_email_header(from_address)
            if clean_from:
                root_msg["From"] = clean_from

        if to_recipients:
            cleaned_to = [
                ShiftService._sanitize_email_header(r)
                for r in to_recipients
                if ShiftService._sanitize_email_header(r)
            ]
            if cleaned_to:
                root_msg["To"] = ", ".join(cleaned_to)

        if cc_recipients:
            cleaned_cc = [
                ShiftService._sanitize_email_header(r)
                for r in cc_recipients
                if ShiftService._sanitize_email_header(r)
            ]
            if cleaned_cc:
                root_msg["Cc"] = ", ".join(cleaned_cc)

        raw_log_id = str(log_detail.log_id or f"{log_detail.id}")
        safe_id = re.sub(r"[^A-Za-z0-9._-]", "_", raw_log_id).strip("._") or str(log_detail.id)
        filename = f"ShiftLog_{safe_id}.eml" if not safe_id.lower().startswith("shiftlog_") else f"{safe_id}.eml"

        return root_msg.as_bytes(), filename

