"""Admin Domain Service

Implements operational metrics, supervisor and admin account lifecycle management,
main/sub-department management, shift management, administrative notes, and compliance audit reporting.
"""
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from fastapi import HTTPException, status

from ..core.security import hash_password
from ..database.bootstrap_admin import validate_password_strength
from ..database.connection import get_db_connection, get_db_transaction
from ..repositories.user_repo import UserRepository
from ..repositories.department_repo import DepartmentRepository
from ..repositories.shift_log_repo import ShiftLogRepository, CommentRepository
from ..repositories.audit_repo import AuditRepository

from ..schemas.admin import (
    AdminDashboardStats,
    DepartmentMetric,
    ShiftMetric,
    SupervisorCreateRequest,
    AdminCreateRequest,
    MainDepartmentCreate,
    MainDepartmentUpdate,
    MainDepartmentResponse,
    SubDepartmentCreate,
    SubDepartmentUpdate,
    SubDepartmentResponse,
    ShiftCreate,
    ShiftUpdate,
    ShiftResponse,
    AuditLogItem,
    AuditLogListResponse,
)
from ..schemas.auth import UserProfileResponse


class AdminService:
    @staticmethod
    def get_dashboard_stats(db_path: Optional[str] = None) -> AdminDashboardStats:
        """Calculates accurate operational aggregations from real database data."""
        with get_db_connection(db_path) as conn:
            # 1. Total & outcome counts
            row = conn.execute("""
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN target_outcome = 'achieved' THEN 1 ELSE 0 END) as achieved,
                    SUM(CASE WHEN target_outcome = 'not_achieved' THEN 1 ELSE 0 END) as unachieved,
                    SUM(CASE WHEN handover_status = 'pending' THEN 1 ELSE 0 END) as pending
                FROM shift_logs;
            """).fetchone()

            total_logs = row["total"] or 0
            achieved = row["achieved"] or 0
            unachieved = row["unachieved"] or 0
            pending = row["pending"] or 0
            achievement_rate = round((achieved / total_logs) * 100, 1) if total_logs > 0 else 0.0

            # 2. Supervisor counts
            sup_row = conn.execute("""
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN is_active = 1 THEN 1 ELSE 0 END) as active
                FROM users
                WHERE role = 'supervisor';
            """).fetchone()
            total_supervisors = sup_row["total"] or 0
            active_supervisors = sup_row["active"] or 0

            # 3. Department breakdown (all active Main Departments)
            dept_rows = conn.execute("""
                SELECT 
                    md.id as department_id,
                    md.name as department_name,
                    '' as department_code,
                    COUNT(sl.id) as total_logs,
                    SUM(CASE WHEN sl.target_outcome = 'achieved' THEN 1 ELSE 0 END) as achieved_count,
                    SUM(CASE WHEN sl.target_outcome = 'not_achieved' THEN 1 ELSE 0 END) as unachieved_count,
                    SUM(CASE WHEN sl.handover_status = 'pending' THEN 1 ELSE 0 END) as pending_handovers
                FROM main_departments md
                LEFT JOIN (
                    SELECT sl.id, sl.target_outcome, sl.handover_status,
                           COALESCE(sd.main_department_id, sl.department_id) as resolved_main_dept_id
                    FROM shift_logs sl
                    LEFT JOIN sub_departments sd ON sl.sub_department_id = sd.id
                ) sl ON sl.resolved_main_dept_id = md.id
                WHERE md.is_active = 1
                GROUP BY md.id, md.name
                ORDER BY md.name ASC;
            """).fetchall()

            departments = [
                DepartmentMetric(
                    department_id=r["department_id"],
                    department_name=r["department_name"],
                    department_code=r["department_code"],
                    total_logs=r["total_logs"] or 0,
                    achieved_count=r["achieved_count"] or 0,
                    unachieved_count=r["unachieved_count"] or 0,
                    pending_handovers=r["pending_handovers"] or 0,
                )
                for r in dept_rows
            ]

            # 4. Shift breakdown
            shift_rows = conn.execute("""
                SELECT 
                    shift_type,
                    COUNT(*) as total_logs,
                    SUM(CASE WHEN target_outcome = 'achieved' THEN 1 ELSE 0 END) as achieved_count,
                    SUM(CASE WHEN target_outcome = 'not_achieved' THEN 1 ELSE 0 END) as unachieved_count
                FROM shift_logs
                GROUP BY shift_type;
            """).fetchall()

            shifts_map = {r["shift_type"]: r for r in shift_rows}
            shifts = []
            for s_type in ["first", "second", "third"]:
                if s_type in shifts_map:
                    r = shifts_map[s_type]
                    shifts.append(ShiftMetric(
                        shift_type=s_type,
                        total_logs=r["total_logs"] or 0,
                        achieved_count=r["achieved_count"] or 0,
                        unachieved_count=r["unachieved_count"] or 0,
                    ))
                else:
                    shifts.append(ShiftMetric(
                        shift_type=s_type,
                        total_logs=0,
                        achieved_count=0,
                        unachieved_count=0,
                    ))

            return AdminDashboardStats(
                total_logs=total_logs,
                achieved_count=achieved,
                unachieved_count=unachieved,
                pending_handovers_count=pending,
                achievement_rate_pct=achievement_rate,
                total_supervisors=total_supervisors,
                active_supervisors=active_supervisors,
                departments=departments,
                shifts=shifts,
            )

    # -------------------------------------------------------------------------
    # Supervisor Management
    # -------------------------------------------------------------------------
    @staticmethod
    def list_supervisors(db_path: Optional[str] = None) -> List[UserProfileResponse]:
        with get_db_connection(db_path) as conn:
            rows = UserRepository.list_all(conn, role="supervisor")
            return [
                UserProfileResponse(
                    id=r["id"],
                    username=r["username"],
                    full_name=r["full_name"],
                    role=r["role"],
                    department_id=r["department_id"],
                    department_name=r.get("department_name"),
                    department_code=r.get("department_code"),
                    main_department_id=r.get("main_department_id") or r.get("department_id"),
                    main_department_name=r.get("main_department_name") or r.get("department_name"),
                    is_active=bool(r["is_active"]),
                )
                for r in rows
            ]

    @staticmethod
    def create_supervisor(
        data: SupervisorCreateRequest,
        admin: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> UserProfileResponse:
        try:
            validate_password_strength(data.password)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e),
            )
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        with get_db_connection(db_path) as conn:
            existing = UserRepository.get_by_username(conn, data.username)
            if existing:
                # Exact message required by update.pdf and Phase 8.3
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Supervisor already registered. Please check the existing Supervisor account.",
                )

        hashed_pwd = hash_password(data.password)
        main_dept_id = data.main_department_id or data.department_id
        legacy_dept_id = data.department_id

        with get_db_transaction(db_path) as conn:
            user_id = UserRepository.create(
                conn,
                username=data.username,
                password_hash=hashed_pwd,
                full_name=data.full_name,
                role="supervisor",
                department_id=legacy_dept_id,
                main_department_id=main_dept_id,
                timestamp=now_utc,
            )

            # Audit record
            AuditRepository.log(
                conn,
                entity_type="user",
                entity_id=user_id,
                action="CREATE",
                actor_user_id=admin["id"],
                actor_username=admin["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state=None,
                new_state={
                    "username": data.username,
                    "full_name": data.full_name,
                    "role": "supervisor",
                    "main_department_id": main_dept_id,
                    "is_active": True,
                },
                timestamp=now_utc,
            )

        with get_db_connection(db_path) as conn:
            user_row = UserRepository.get_by_id(conn, user_id)
            return UserProfileResponse(
                id=user_row["id"],
                username=user_row["username"],
                full_name=user_row["full_name"],
                role=user_row["role"],
                department_id=user_row.get("department_id"),
                department_name=user_row.get("department_name"),
                department_code=user_row.get("department_code"),
                main_department_id=user_row.get("main_department_id"),
                main_department_name=user_row.get("main_department_name") or user_row.get("department_name"),
                is_active=bool(user_row["is_active"]),
            )

    @staticmethod
    def set_supervisor_status(
        user_id: int,
        is_active: bool,
        admin: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> None:
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        with get_db_transaction(db_path) as conn:
            target = UserRepository.get_by_id(conn, user_id)
            if not target:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"User with ID {user_id} was not found.",
                )

            if target["id"] == admin["id"]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Administrators cannot modify their own active status.",
                )

            int_status = 1 if is_active else 0
            UserRepository.set_active_status(conn, user_id, int_status, now_utc)

            # Invalidate sessions if deactivated
            if not is_active:
                UserRepository.delete_sessions_for_user(conn, user_id)

            action = "ACTIVATE" if is_active else "DEACTIVATE"
            AuditRepository.log(
                conn,
                entity_type="user",
                entity_id=user_id,
                action=action,
                actor_user_id=admin["id"],
                actor_username=admin["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state={"is_active": bool(target["is_active"])},
                new_state={"is_active": is_active},
                timestamp=now_utc,
            )

    @staticmethod
    def reset_supervisor_password(
        user_id: int,
        new_password: str,
        admin: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> None:
        try:
            validate_password_strength(new_password)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e),
            )
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        with get_db_transaction(db_path) as conn:
            target = UserRepository.get_by_id(conn, user_id)
            if not target:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

            hashed_pwd = hash_password(new_password)
            UserRepository.update_password(conn, user_id, hashed_pwd, now_utc)
            UserRepository.delete_sessions_for_user(conn, user_id)

            AuditRepository.log(
                conn,
                entity_type="user",
                entity_id=user_id,
                action="UPDATE",
                actor_user_id=admin["id"],
                actor_username=admin["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state={"action": "password_reset"},
                new_state={"action": "password_reset_success"},
                timestamp=now_utc,
            )

    @staticmethod
    def delete_supervisor(
        user_id: int,
        admin: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with get_db_transaction(db_path) as conn:
            target = UserRepository.get_by_id(conn, user_id)
            if not target:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supervisor not found.")
            if target["role"] != "supervisor":
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Target user is not a supervisor.")

            # Invalidate any active sessions immediately
            UserRepository.delete_sessions_for_user(conn, user_id)

            logs_count = UserRepository.count_shift_logs_by_user(conn, user_id)
            if logs_count > 0:
                # Soft-delete: preserve historical shift logs completely
                UserRepository.set_active_status(conn, user_id, 0, now_utc)
                audit_action = "DEACTIVATE"
                message = f"Supervisor '{target['username']}' deleted. Historical shift logs ({logs_count}) remain completely preserved."
            else:
                UserRepository.delete_user(conn, user_id)
                audit_action = "DEACTIVATE"
                message = f"Supervisor '{target['username']}' deleted successfully."

            AuditRepository.log(
                conn,
                entity_type="user",
                entity_id=user_id,
                action=audit_action,
                actor_user_id=admin["id"],
                actor_username=admin["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state={"username": target["username"], "is_active": bool(target["is_active"])},
                new_state={"action": "delete_supervisor", "logs_preserved": logs_count},
                timestamp=now_utc,
            )
            return {"success": True, "message": message}

    # -------------------------------------------------------------------------
    # Admin Management
    # -------------------------------------------------------------------------
    @staticmethod
    def list_admins(db_path: Optional[str] = None) -> List[UserProfileResponse]:
        with get_db_connection(db_path) as conn:
            rows = UserRepository.list_all(conn, role="admin")
            return [
                UserProfileResponse(
                    id=r["id"],
                    username=r["username"],
                    full_name=r["full_name"],
                    role=r["role"],
                    is_active=bool(r["is_active"]),
                )
                for r in rows
            ]

    @staticmethod
    def create_admin(
        data: AdminCreateRequest,
        current_admin: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> UserProfileResponse:
        try:
            validate_password_strength(data.password)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e),
            )
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        with get_db_connection(db_path) as conn:
            existing = UserRepository.get_by_username(conn, data.username)
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Admin with username '{data.username}' already exists.",
                )

        hashed_pwd = hash_password(data.password)

        with get_db_transaction(db_path) as conn:
            user_id = UserRepository.create(
                conn,
                username=data.username,
                password_hash=hashed_pwd,
                full_name=data.full_name,
                role="admin",
                department_id=None,
                main_department_id=None,
                timestamp=now_utc,
            )

            AuditRepository.log(
                conn,
                entity_type="user",
                entity_id=user_id,
                action="CREATE",
                actor_user_id=current_admin["id"],
                actor_username=current_admin["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state=None,
                new_state={"username": data.username, "full_name": data.full_name, "role": "admin", "is_active": True},
                timestamp=now_utc,
            )

        with get_db_connection(db_path) as conn:
            user_row = UserRepository.get_by_id(conn, user_id)
            return UserProfileResponse(
                id=user_row["id"],
                username=user_row["username"],
                full_name=user_row["full_name"],
                role=user_row["role"],
                is_active=bool(user_row["is_active"]),
            )

    @staticmethod
    def set_admin_status(
        user_id: int,
        is_active: bool,
        current_admin: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> None:
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        with get_db_transaction(db_path) as conn:
            target = UserRepository.get_by_id(conn, user_id)
            if not target:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Admin not found.")

            if target["id"] == current_admin["id"] and not is_active:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Administrators cannot deactivate their own account.",
                )

            if not is_active:
                active_count = UserRepository.count_active_admins(conn)
                if active_count <= 1:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Cannot deactivate the last active administrator.",
                    )

            int_status = 1 if is_active else 0
            UserRepository.set_active_status(conn, user_id, int_status, now_utc)
            if not is_active:
                UserRepository.delete_sessions_for_user(conn, user_id)

            AuditRepository.log(
                conn,
                entity_type="user",
                entity_id=user_id,
                action="ACTIVATE" if is_active else "DEACTIVATE",
                actor_user_id=current_admin["id"],
                actor_username=current_admin["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state={"is_active": bool(target["is_active"])},
                new_state={"is_active": is_active},
                timestamp=now_utc,
            )

    @staticmethod
    def reset_admin_password(
        user_id: int,
        new_password: str,
        current_admin: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> None:
        try:
            validate_password_strength(new_password)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e),
            )
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        with get_db_transaction(db_path) as conn:
            target = UserRepository.get_by_id(conn, user_id)
            if not target or target["role"] != "admin":
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Admin account not found.")

            hashed_pwd = hash_password(new_password)
            UserRepository.update_password(conn, user_id, hashed_pwd, now_utc)
            UserRepository.delete_sessions_for_user(conn, user_id)

            AuditRepository.log(
                conn,
                entity_type="user",
                entity_id=user_id,
                action="UPDATE",
                actor_user_id=current_admin["id"],
                actor_username=current_admin["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state={"action": "admin_password_reset"},
                new_state={"action": "admin_password_reset_success"},
                timestamp=now_utc,
            )

    @staticmethod
    def delete_admin(
        user_id: int,
        current_admin: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with get_db_transaction(db_path) as conn:
            target = UserRepository.get_by_id(conn, user_id)
            if not target:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Administrator not found.")
            if target["role"] != "admin":
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Target user is not an administrator.")

            if target["id"] == current_admin["id"]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="You cannot delete your own logged-in administrator account.",
                )

            active_admins = UserRepository.count_active_admins(conn)
            if active_admins <= 1 and target["is_active"]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot delete the last remaining active administrator.",
                )

            # Invalidate any active sessions immediately
            UserRepository.delete_sessions_for_user(conn, user_id)

            logs_count = UserRepository.count_shift_logs_by_user(conn, user_id)
            if logs_count > 0:
                UserRepository.set_active_status(conn, user_id, 0, now_utc)
                audit_action = "DEACTIVATE"
                message = f"Administrator '{target['username']}' deleted. Historical records preserved."
            else:
                try:
                    UserRepository.delete_user(conn, user_id)
                    audit_action = "DEACTIVATE"
                    message = f"Administrator '{target['username']}' deleted successfully."
                except Exception:
                    UserRepository.set_active_status(conn, user_id, 0, now_utc)
                    audit_action = "DEACTIVATE"
                    message = f"Administrator '{target['username']}' deleted. Historical records preserved."

            AuditRepository.log(
                conn,
                entity_type="user",
                entity_id=user_id,
                action=audit_action,
                actor_user_id=current_admin["id"],
                actor_username=current_admin["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state={"username": target["username"], "is_active": bool(target["is_active"])},
                new_state={"action": "delete_admin"},
                timestamp=now_utc,
            )
            return {"success": True, "message": message}

    # -------------------------------------------------------------------------
    # Main Department Management
    # -------------------------------------------------------------------------
    @staticmethod
    def list_main_departments(active_only: bool = False, db_path: Optional[str] = None) -> List[MainDepartmentResponse]:
        with get_db_connection(db_path) as conn:
            rows = DepartmentRepository.list_main_departments(conn, active_only=active_only)
            return [
                MainDepartmentResponse(
                    id=r["id"],
                    name=r["name"],
                    description=r.get("description"),
                    is_active=bool(r["is_active"]),
                    created_at=r["created_at"],
                    updated_at=r.get("updated_at"),
                    sub_departments_count=r.get("sub_departments_count", 0),
                )
                for r in rows
            ]

    @staticmethod
    def create_main_department(
        data: MainDepartmentCreate,
        admin: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> MainDepartmentResponse:
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with get_db_transaction(db_path) as conn:
            existing = DepartmentRepository.get_main_department_by_name(conn, data.name)
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Main Department '{data.name}' already exists.",
                )

            dept_id = DepartmentRepository.create_main_department(conn, data.name, data.description, now_utc)
            
            # Also auto-create a default sub-department so it is immediately operational
            sub_name = f"{data.name} - General"
            DepartmentRepository.create_sub_department(conn, dept_id, sub_name, "Primary operational area", now_utc)

            AuditRepository.log(
                conn,
                entity_type="user",
                entity_id=dept_id,
                action="CREATE",
                actor_user_id=admin["id"],
                actor_username=admin["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state=None,
                new_state={"entity": "main_department", "name": data.name, "description": data.description},
                timestamp=now_utc,
            )

        with get_db_connection(db_path) as conn:
            row = DepartmentRepository.get_main_department_by_id(conn, dept_id)
            return MainDepartmentResponse(
                id=row["id"],
                name=row["name"],
                description=row.get("description"),
                is_active=bool(row["is_active"]),
                created_at=row["created_at"],
                updated_at=row.get("updated_at"),
                sub_departments_count=1,
            )

    @staticmethod
    def update_main_department(
        dept_id: int,
        data: MainDepartmentUpdate,
        admin: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> MainDepartmentResponse:
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with get_db_transaction(db_path) as conn:
            target = DepartmentRepository.get_main_department_by_id(conn, dept_id)
            if not target:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Main Department not found.")

            dup = DepartmentRepository.get_main_department_by_name(conn, data.name)
            if dup and dup["id"] != dept_id:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Department name '{data.name}' is already in use.")

            DepartmentRepository.update_main_department(conn, dept_id, data.name, data.description, now_utc)

            AuditRepository.log(
                conn,
                entity_type="user",
                entity_id=dept_id,
                action="UPDATE",
                actor_user_id=admin["id"],
                actor_username=admin["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state={"entity": "main_department", "name": target["name"], "description": target.get("description")},
                new_state={"entity": "main_department", "name": data.name, "description": data.description},
                timestamp=now_utc,
            )

        with get_db_connection(db_path) as conn:
            row = DepartmentRepository.get_main_department_by_id(conn, dept_id)
            return MainDepartmentResponse(
                id=row["id"],
                name=row["name"],
                description=row.get("description"),
                is_active=bool(row["is_active"]),
                created_at=row["created_at"],
                updated_at=row.get("updated_at"),
            )

    @staticmethod
    def set_main_department_status(
        dept_id: int,
        is_active: bool,
        admin: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> None:
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with get_db_transaction(db_path) as conn:
            target = DepartmentRepository.get_main_department_by_id(conn, dept_id)
            if not target:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Main Department not found.")

            int_status = 1 if is_active else 0
            DepartmentRepository.set_main_department_status(conn, dept_id, int_status, now_utc)

            AuditRepository.log(
                conn,
                entity_type="user",
                entity_id=dept_id,
                action="ACTIVATE" if is_active else "DEACTIVATE",
                actor_user_id=admin["id"],
                actor_username=admin["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state={"entity": "main_department", "is_active": bool(target["is_active"])},
                new_state={"entity": "main_department", "is_active": is_active},
                timestamp=now_utc,
            )

    @staticmethod
    def delete_main_department(
        main_dept_id: int,
        admin: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with get_db_transaction(db_path) as conn:
            target = DepartmentRepository.get_main_department_by_id(conn, main_dept_id)
            if not target:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Main Department not found.")

            logs_count = DepartmentRepository.count_shift_logs_by_main_department(conn, main_dept_id)

            # Operational cascade: Deactivate Main Department, its Sub-Departments, and assigned Supervisors
            DepartmentRepository.set_main_department_status(conn, main_dept_id, 0, now_utc)
            conn.execute("UPDATE sub_departments SET is_active = 0, updated_at = ? WHERE main_department_id = ?;", (now_utc, main_dept_id))
            conn.execute(
                "UPDATE users SET is_active = 0, updated_at = ? WHERE role = 'supervisor' AND (main_department_id = ? OR (main_department_id IS NULL AND department_id = ?));",
                (now_utc, main_dept_id, main_dept_id),
            )
            # Invalidate all active sessions for cascaded supervisors immediately
            conn.execute(
                "DELETE FROM sessions WHERE user_id IN (SELECT id FROM users WHERE role = 'supervisor' AND (main_department_id = ? OR (main_department_id IS NULL AND department_id = ?)));",
                (main_dept_id, main_dept_id),
            )

            if logs_count > 0:
                action = "DEACTIVATE"
                message = f"Main Department '{target['name']}' deleted. Associated sub-departments and supervisor accounts removed from active operations. Historical shift logs ({logs_count}) remain completely preserved."
            else:
                try:
                    DepartmentRepository.delete_main_department(conn, main_dept_id)
                except Exception:
                    pass
                action = "DEACTIVATE"
                message = f"Main Department '{target['name']}' deleted. Associated sub-departments and supervisor accounts removed from active operations."

            AuditRepository.log(
                conn,
                entity_type="user",
                entity_id=main_dept_id,
                action=action,
                actor_user_id=admin["id"],
                actor_username=admin["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state={"entity": "main_department", "name": target["name"], "is_active": bool(target["is_active"])},
                new_state={"action": "delete_main_department", "logs_preserved": logs_count},
                timestamp=now_utc,
            )
            return {"success": True, "message": message}

    # -------------------------------------------------------------------------
    # Sub-Department Management
    # -------------------------------------------------------------------------
    @staticmethod
    def list_sub_departments(
        main_department_id: Optional[int] = None,
        active_only: bool = False,
        db_path: Optional[str] = None,
    ) -> List[SubDepartmentResponse]:
        with get_db_connection(db_path) as conn:
            rows = DepartmentRepository.list_sub_departments(conn, main_department_id=main_department_id, active_only=active_only)
            return [
                SubDepartmentResponse(
                    id=r["id"],
                    main_department_id=r["main_department_id"],
                    main_department_name=r.get("main_department_name"),
                    name=r["name"],
                    description=r.get("description"),
                    is_active=bool(r["is_active"]),
                    created_at=r["created_at"],
                    updated_at=r.get("updated_at"),
                )
                for r in rows
            ]

    @staticmethod
    def create_sub_department(
        data: SubDepartmentCreate,
        admin: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> SubDepartmentResponse:
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with get_db_transaction(db_path) as conn:
            main_dept = DepartmentRepository.get_main_department_by_id(conn, data.main_department_id)
            if not main_dept:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parent Main Department not found.")

            dup = DepartmentRepository.get_sub_department_by_name(conn, data.main_department_id, data.name)
            if dup:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Sub-Department '{data.name}' already exists under '{main_dept['name']}'.",
                )

            sub_id = DepartmentRepository.create_sub_department(
                conn, data.main_department_id, data.name, data.description, now_utc
            )

            AuditRepository.log(
                conn,
                entity_type="user",
                entity_id=sub_id,
                action="CREATE",
                actor_user_id=admin["id"],
                actor_username=admin["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state=None,
                new_state={"entity": "sub_department", "main_department_id": data.main_department_id, "name": data.name, "description": data.description},
                timestamp=now_utc,
            )

        with get_db_connection(db_path) as conn:
            row = DepartmentRepository.get_sub_department_by_id(conn, sub_id)
            return SubDepartmentResponse(
                id=row["id"],
                main_department_id=row["main_department_id"],
                main_department_name=row.get("main_department_name"),
                name=row["name"],
                description=row.get("description"),
                is_active=bool(row["is_active"]),
                created_at=row["created_at"],
                updated_at=row.get("updated_at"),
            )

    @staticmethod
    def update_sub_department(
        sub_id: int,
        data: SubDepartmentUpdate,
        admin: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> SubDepartmentResponse:
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with get_db_transaction(db_path) as conn:
            target = DepartmentRepository.get_sub_department_by_id(conn, sub_id)
            if not target:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sub-Department not found.")

            dup = DepartmentRepository.get_sub_department_by_name(conn, target["main_department_id"], data.name)
            if dup and dup["id"] != sub_id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Sub-Department '{data.name}' already exists under this Main Department.",
                )

            DepartmentRepository.update_sub_department(conn, sub_id, data.name, data.description, now_utc)

            AuditRepository.log(
                conn,
                entity_type="user",
                entity_id=sub_id,
                action="UPDATE",
                actor_user_id=admin["id"],
                actor_username=admin["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state={"entity": "sub_department", "name": target["name"], "description": target.get("description")},
                new_state={"entity": "sub_department", "name": data.name, "description": data.description},
                timestamp=now_utc,
            )

        with get_db_connection(db_path) as conn:
            row = DepartmentRepository.get_sub_department_by_id(conn, sub_id)
            return SubDepartmentResponse(
                id=row["id"],
                main_department_id=row["main_department_id"],
                main_department_name=row.get("main_department_name"),
                name=row["name"],
                description=row.get("description"),
                is_active=bool(row["is_active"]),
                created_at=row["created_at"],
                updated_at=row.get("updated_at"),
            )

    @staticmethod
    def set_sub_department_status(
        sub_id: int,
        is_active: bool,
        admin: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> None:
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with get_db_transaction(db_path) as conn:
            target = DepartmentRepository.get_sub_department_by_id(conn, sub_id)
            if not target:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sub-Department not found.")

            int_status = 1 if is_active else 0
            DepartmentRepository.set_sub_department_status(conn, sub_id, int_status, now_utc)

            AuditRepository.log(
                conn,
                entity_type="user",
                entity_id=sub_id,
                action="ACTIVATE" if is_active else "DEACTIVATE",
                actor_user_id=admin["id"],
                actor_username=admin["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state={"entity": "sub_department", "is_active": bool(target["is_active"])},
                new_state={"entity": "sub_department", "is_active": is_active},
                timestamp=now_utc,
            )

    @staticmethod
    def delete_sub_department(
        sub_id: int,
        admin: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with get_db_transaction(db_path) as conn:
            target = DepartmentRepository.get_sub_department_by_id(conn, sub_id)
            if not target:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sub-Department not found.")

            logs_count = DepartmentRepository.count_shift_logs_by_sub_department(conn, sub_id)
            if logs_count > 0:
                # Soft-delete to preserve all shift logs
                DepartmentRepository.set_sub_department_status(conn, sub_id, 0, now_utc)
                action = "DEACTIVATE"
                message = f"Sub-Department '{target['name']}' deleted. Historical shift logs ({logs_count}) remain completely preserved."
            else:
                DepartmentRepository.delete_sub_department(conn, sub_id)
                action = "DEACTIVATE"
                message = f"Sub-Department '{target['name']}' deleted successfully."

            AuditRepository.log(
                conn,
                entity_type="user",
                entity_id=sub_id,
                action=action,
                actor_user_id=admin["id"],
                actor_username=admin["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state={"entity": "sub_department", "name": target["name"], "is_active": bool(target["is_active"])},
                new_state={"action": "delete_sub_department", "logs_preserved": logs_count},
                timestamp=now_utc,
            )
            return {"success": True, "message": message}

    # -------------------------------------------------------------------------
    # Shift Management
    # -------------------------------------------------------------------------
    @staticmethod
    def list_shifts(active_only: bool = False, db_path: Optional[str] = None) -> List[ShiftResponse]:
        with get_db_connection(db_path) as conn:
            rows = DepartmentRepository.list_shifts(conn, active_only=active_only)
            return [
                ShiftResponse(
                    id=r["id"],
                    shift_name=r["shift_name"],
                    shift_code=r["shift_code"],
                    start_time=r["start_time"],
                    end_time=r["end_time"],
                    is_active=bool(r["is_active"]),
                    created_at=r["created_at"],
                    updated_at=r.get("updated_at"),
                    historical_logs_count=r.get("historical_logs_count", 0),
                )
                for r in rows
            ]

    @staticmethod
    def create_shift(
        data: ShiftCreate,
        admin: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> ShiftResponse:
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with get_db_transaction(db_path) as conn:
            dup = DepartmentRepository.get_shift_by_code(conn, data.shift_code)
            if dup:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Shift with code '{data.shift_code}' already exists.",
                )

            shift_id = DepartmentRepository.create_shift(
                conn, data.shift_name, data.shift_code, data.start_time, data.end_time, now_utc
            )

            AuditRepository.log(
                conn,
                entity_type="user",
                entity_id=shift_id,
                action="CREATE",
                actor_user_id=admin["id"],
                actor_username=admin["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state=None,
                new_state={"entity": "shift", "shift_name": data.shift_name, "shift_code": data.shift_code, "start_time": data.start_time, "end_time": data.end_time},
                timestamp=now_utc,
            )

        with get_db_connection(db_path) as conn:
            row = DepartmentRepository.get_shift_by_id(conn, shift_id)
            return ShiftResponse(
                id=row["id"],
                shift_name=row["shift_name"],
                shift_code=row["shift_code"],
                start_time=row["start_time"],
                end_time=row["end_time"],
                is_active=bool(row["is_active"]),
                created_at=row["created_at"],
                updated_at=row.get("updated_at"),
            )

    @staticmethod
    def update_shift(
        shift_id: int,
        data: ShiftUpdate,
        admin: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> ShiftResponse:
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with get_db_transaction(db_path) as conn:
            target = DepartmentRepository.get_shift_by_id(conn, shift_id)
            if not target:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shift not found.")

            dup = DepartmentRepository.get_shift_by_code(conn, data.shift_code)
            if dup and dup["id"] != shift_id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Shift with code '{data.shift_code}' already exists.",
                )

            DepartmentRepository.update_shift(
                conn, shift_id, data.shift_name, data.shift_code, data.start_time, data.end_time, now_utc
            )

            AuditRepository.log(
                conn,
                entity_type="user",
                entity_id=shift_id,
                action="UPDATE",
                actor_user_id=admin["id"],
                actor_username=admin["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state={"entity": "shift", "shift_name": target["shift_name"], "shift_code": target["shift_code"], "start_time": target["start_time"], "end_time": target["end_time"]},
                new_state={"entity": "shift", "shift_name": data.shift_name, "shift_code": data.shift_code, "start_time": data.start_time, "end_time": data.end_time},
                timestamp=now_utc,
            )

        with get_db_connection(db_path) as conn:
            row = DepartmentRepository.get_shift_by_id(conn, shift_id)
            return ShiftResponse(
                id=row["id"],
                shift_name=row["shift_name"],
                shift_code=row["shift_code"],
                start_time=row["start_time"],
                end_time=row["end_time"],
                is_active=bool(row["is_active"]),
                created_at=row["created_at"],
                updated_at=row.get("updated_at"),
            )

    @staticmethod
    def set_shift_status(
        shift_id: int,
        is_active: bool,
        admin: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> None:
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with get_db_transaction(db_path) as conn:
            target = DepartmentRepository.get_shift_by_id(conn, shift_id)
            if not target:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shift not found.")

            int_status = 1 if is_active else 0
            DepartmentRepository.set_shift_status(conn, shift_id, int_status, now_utc)

            AuditRepository.log(
                conn,
                entity_type="user",
                entity_id=shift_id,
                action="ACTIVATE" if is_active else "DEACTIVATE",
                actor_user_id=admin["id"],
                actor_username=admin["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state={"entity": "shift", "is_active": bool(target["is_active"])},
                new_state={"entity": "shift", "is_active": is_active},
                timestamp=now_utc,
            )

    @staticmethod
    def delete_shift(
        shift_id: int,
        admin: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with get_db_transaction(db_path) as conn:
            target = DepartmentRepository.get_shift_by_id(conn, shift_id)
            if not target:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shift not found.")

            logs_count = DepartmentRepository.count_shift_logs_by_shift(conn, shift_id)
            if logs_count > 0:
                # Scenario B: Shift Has Historical References -> permanently block deletion
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="This shift cannot be permanently deleted because historical shift logs are associated with it. You can deactivate this shift instead.",
                )

            # Scenario A: Shift Has No Historical References -> allow permanent deletion
            DepartmentRepository.delete_shift(conn, shift_id)

            AuditRepository.log(
                conn,
                entity_type="user",
                entity_id=shift_id,
                action="DEACTIVATE",
                actor_user_id=admin["id"],
                actor_username=admin["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state={"entity": "shift", "shift_name": target["shift_name"], "shift_code": target["shift_code"]},
                new_state={"action": "delete_shift", "shift_code": target["shift_code"]},
                timestamp=now_utc,
            )
            return {"success": True, "message": f"Shift '{target['shift_name']} ({target['shift_code']})' deleted successfully."}

    # -------------------------------------------------------------------------
    # Comments & Audit Logs
    # -------------------------------------------------------------------------
    @staticmethod
    def add_comment(
        shift_log_id: int,
        comment_text: str,
        admin: Dict[str, Any],
        ip_address: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> int:
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        with get_db_transaction(db_path) as conn:
            log_exists = ShiftLogRepository.get_by_id(conn, shift_log_id)
            if not log_exists:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Shift log with ID {shift_log_id} was not found.",
                )

            comment_id = CommentRepository.create(
                conn,
                shift_log_id=shift_log_id,
                admin_id=admin["id"],
                comment_text=comment_text,
                timestamp=now_utc,
            )

            # Audit comment
            AuditRepository.log(
                conn,
                entity_type="comment",
                entity_id=comment_id,
                action="COMMENT",
                actor_user_id=admin["id"],
                actor_username=admin["username"],
                ip_address=ip_address or "127.0.0.1",
                previous_state=None,
                new_state={
                    "shift_log_id": shift_log_id,
                    "log_id": log_exists["log_id"],
                    "comment_text": comment_text,
                },
                timestamp=now_utc,
            )

        return comment_id

    @staticmethod
    def list_audit_logs(
        entity_type: Optional[str] = None,
        page: int = 1,
        page_size: int = 50,
        db_path: Optional[str] = None,
    ) -> AuditLogListResponse:
        page = max(1, page)
        page_size = min(max(1, page_size), 100)
        offset = (page - 1) * page_size

        with get_db_connection(db_path) as conn:
            count_query = "SELECT COUNT(*) as cnt FROM audit_logs"
            params = []
            if entity_type:
                count_query += " WHERE entity_type = ?"
                params.append(entity_type)
            count_query += ";"
            total = conn.execute(count_query, params).fetchone()["cnt"]

            rows = AuditRepository.list_all(conn, entity_type=entity_type, limit=page_size, offset=offset)

        items = [AuditLogItem(**dict(r)) for r in rows]
        return AuditLogListResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
        )
