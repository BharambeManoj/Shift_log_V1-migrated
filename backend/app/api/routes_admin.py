"""Admin Endpoints Router

Enforces administrative permissions on all management, audit, and analytics APIs.
"""
from typing import List, Optional
from fastapi import APIRouter, Request, Depends, Query, status
from ..schemas.admin import (
    AdminDashboardStats,
    SupervisorCreateRequest,
    SupervisorStatusRequest,
    AdminCreateRequest,
    PasswordResetRequest,
    MainDepartmentCreate,
    MainDepartmentUpdate,
    MainDepartmentResponse,
    SubDepartmentCreate,
    SubDepartmentUpdate,
    SubDepartmentResponse,
    ShiftCreate,
    ShiftUpdate,
    ShiftResponse,
    AdminCommentCreate,
    AuditLogListResponse,
)
from ..schemas.auth import UserProfileResponse
from ..services.admin_service import AdminService
from .deps import require_admin, get_client_ip

router = APIRouter(prefix="/api/admin", tags=["Admin Management"])


@router.get("/dashboard-stats", response_model=AdminDashboardStats)
async def get_dashboard_stats(
    admin: dict = Depends(require_admin),
):
    """Returns aggregated operational analytics across departments and shifts."""
    return AdminService.get_dashboard_stats()


# -----------------------------------------------------------------------------
# Supervisor Management
# -----------------------------------------------------------------------------
@router.get("/supervisors", response_model=List[UserProfileResponse])
async def list_supervisors(
    admin: dict = Depends(require_admin),
):
    """Returns a list of all supervisors with their active status and department assignment."""
    return AdminService.list_supervisors()


@router.post("/supervisors", response_model=UserProfileResponse, status_code=status.HTTP_201_CREATED)
async def create_supervisor(
    payload: SupervisorCreateRequest,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Provisions a new supervisor account with Argon2id password hashing."""
    client_ip = get_client_ip(request)
    return AdminService.create_supervisor(
        data=payload,
        admin=admin,
        ip_address=client_ip,
    )


@router.patch("/supervisors/{id}/status", status_code=status.HTTP_200_OK)
async def set_supervisor_status(
    id: int,
    payload: SupervisorStatusRequest,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Activates or deactivates a supervisor account. Preserves all historical records."""
    client_ip = get_client_ip(request)
    AdminService.set_supervisor_status(
        user_id=id,
        is_active=payload.is_active,
        admin=admin,
        ip_address=client_ip,
    )
    action_text = "activated" if payload.is_active else "deactivated"
    return {"success": True, "message": f"Supervisor account {action_text} successfully."}


@router.post("/supervisors/{id}/reset-password", status_code=status.HTTP_200_OK)
async def reset_supervisor_password(
    id: int,
    payload: PasswordResetRequest,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Resets a supervisor's password with Argon2id hashing and invalidates active sessions."""
    client_ip = get_client_ip(request)
    AdminService.reset_supervisor_password(
        user_id=id,
        new_password=payload.new_password,
        admin=admin,
        ip_address=client_ip,
    )
    return {"success": True, "message": "Supervisor password reset successfully."}


@router.delete("/supervisors/{id}", status_code=status.HTTP_200_OK)
async def delete_supervisor(
    id: int,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Safely deletes a supervisor. Historical shift logs remain preserved."""
    client_ip = get_client_ip(request)
    return AdminService.delete_supervisor(
        user_id=id,
        admin=admin,
        ip_address=client_ip,
    )


# -----------------------------------------------------------------------------
# Admin Management
# -----------------------------------------------------------------------------
@router.get("/admins", response_model=List[UserProfileResponse])
async def list_admins(
    admin: dict = Depends(require_admin),
):
    """Returns a list of all administrators."""
    return AdminService.list_admins()


@router.post("/admins", response_model=UserProfileResponse, status_code=status.HTTP_201_CREATED)
async def create_admin(
    payload: AdminCreateRequest,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Provisions a new administrator account."""
    client_ip = get_client_ip(request)
    return AdminService.create_admin(
        data=payload,
        current_admin=admin,
        ip_address=client_ip,
    )


@router.patch("/admins/{id}/status", status_code=status.HTTP_200_OK)
async def set_admin_status(
    id: int,
    payload: SupervisorStatusRequest,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Activates or deactivates an administrator account. Prevents deactivating the last active admin."""
    client_ip = get_client_ip(request)
    AdminService.set_admin_status(
        user_id=id,
        is_active=payload.is_active,
        current_admin=admin,
        ip_address=client_ip,
    )
    action_text = "activated" if payload.is_active else "deactivated"
    return {"success": True, "message": f"Administrator account {action_text} successfully."}


@router.post("/admins/{id}/reset-password", status_code=status.HTTP_200_OK)
async def reset_admin_password(
    id: int,
    payload: PasswordResetRequest,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Resets an administrator's password."""
    client_ip = get_client_ip(request)
    AdminService.reset_admin_password(
        user_id=id,
        new_password=payload.new_password,
        current_admin=admin,
        ip_address=client_ip,
    )
    return {"success": True, "message": "Administrator password reset successfully."}


@router.delete("/admins/{id}", status_code=status.HTTP_200_OK)
async def delete_admin(
    id: int,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Safely deletes an administrator. Protects the last active admin."""
    client_ip = get_client_ip(request)
    return AdminService.delete_admin(
        user_id=id,
        current_admin=admin,
        ip_address=client_ip,
    )


# -----------------------------------------------------------------------------
# Main Department Management
# -----------------------------------------------------------------------------
@router.get("/main-departments", response_model=List[MainDepartmentResponse])
async def list_main_departments(
    admin: dict = Depends(require_admin),
):
    """Returns all Main Departments."""
    return AdminService.list_main_departments(active_only=False)


@router.post("/main-departments", response_model=MainDepartmentResponse, status_code=status.HTTP_201_CREATED)
async def create_main_department(
    payload: MainDepartmentCreate,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Creates a new Main Department."""
    client_ip = get_client_ip(request)
    return AdminService.create_main_department(
        data=payload,
        admin=admin,
        ip_address=client_ip,
    )


@router.put("/main-departments/{id}", response_model=MainDepartmentResponse)
async def update_main_department(
    id: int,
    payload: MainDepartmentUpdate,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Updates / renames an existing Main Department."""
    client_ip = get_client_ip(request)
    return AdminService.update_main_department(
        dept_id=id,
        data=payload,
        admin=admin,
        ip_address=client_ip,
    )


@router.patch("/main-departments/{id}/status", status_code=status.HTTP_200_OK)
async def set_main_department_status(
    id: int,
    payload: SupervisorStatusRequest,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Activates or deactivates a Main Department."""
    client_ip = get_client_ip(request)
    AdminService.set_main_department_status(
        dept_id=id,
        is_active=payload.is_active,
        admin=admin,
        ip_address=client_ip,
    )
    action_text = "activated" if payload.is_active else "deactivated"
    return {"success": True, "message": f"Main Department {action_text} successfully."}


@router.delete("/main-departments/{id}", status_code=status.HTTP_200_OK)
async def delete_main_department(
    id: int,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Safely deletes a Main Department. Historical shift logs remain preserved."""
    client_ip = get_client_ip(request)
    return AdminService.delete_main_department(
        main_dept_id=id,
        admin=admin,
        ip_address=client_ip,
    )


# -----------------------------------------------------------------------------
# Sub-Department Management
# -----------------------------------------------------------------------------
@router.get("/sub-departments", response_model=List[SubDepartmentResponse])
async def list_sub_departments(
    main_department_id: Optional[int] = Query(None, description="Optional Main Department filter"),
    admin: dict = Depends(require_admin),
):
    """Returns all Sub-Departments."""
    return AdminService.list_sub_departments(main_department_id=main_department_id, active_only=False)


@router.post("/sub-departments", response_model=SubDepartmentResponse, status_code=status.HTTP_201_CREATED)
async def create_sub_department(
    payload: SubDepartmentCreate,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Creates a new Sub-Department under a selected Main Department."""
    client_ip = get_client_ip(request)
    return AdminService.create_sub_department(
        data=payload,
        admin=admin,
        ip_address=client_ip,
    )


@router.put("/sub-departments/{id}", response_model=SubDepartmentResponse)
async def update_sub_department(
    id: int,
    payload: SubDepartmentUpdate,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Updates / renames an existing Sub-Department."""
    client_ip = get_client_ip(request)
    return AdminService.update_sub_department(
        sub_id=id,
        data=payload,
        admin=admin,
        ip_address=client_ip,
    )


@router.patch("/sub-departments/{id}/status", status_code=status.HTTP_200_OK)
async def set_sub_department_status(
    id: int,
    payload: SupervisorStatusRequest,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Activates or deactivates a Sub-Department."""
    client_ip = get_client_ip(request)
    AdminService.set_sub_department_status(
        sub_id=id,
        is_active=payload.is_active,
        admin=admin,
        ip_address=client_ip,
    )
    action_text = "activated" if payload.is_active else "deactivated"
    return {"success": True, "message": f"Sub-Department {action_text} successfully."}


@router.delete("/sub-departments/{id}", status_code=status.HTTP_200_OK)
async def delete_sub_department(
    id: int,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Safely deletes a Sub-Department. Historical shift logs remain preserved."""
    client_ip = get_client_ip(request)
    return AdminService.delete_sub_department(
        sub_id=id,
        admin=admin,
        ip_address=client_ip,
    )


# -----------------------------------------------------------------------------
# Shift Management
# -----------------------------------------------------------------------------
@router.get("/shifts", response_model=List[ShiftResponse])
async def list_all_shifts(
    admin: dict = Depends(require_admin),
):
    """Returns all shifts (active and inactive) for admin management."""
    return AdminService.list_shifts(active_only=False)


@router.post("/shifts", response_model=ShiftResponse, status_code=status.HTTP_201_CREATED)
async def create_shift(
    payload: ShiftCreate,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Creates a new shift definition."""
    client_ip = get_client_ip(request)
    return AdminService.create_shift(
        data=payload,
        admin=admin,
        ip_address=client_ip,
    )


@router.put("/shifts/{id}", response_model=ShiftResponse)
async def update_shift(
    id: int,
    payload: ShiftUpdate,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Updates an existing shift definition."""
    client_ip = get_client_ip(request)
    return AdminService.update_shift(
        shift_id=id,
        data=payload,
        admin=admin,
        ip_address=client_ip,
    )


@router.patch("/shifts/{id}/status", status_code=status.HTTP_200_OK)
async def set_shift_status(
    id: int,
    payload: SupervisorStatusRequest,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Activates or deactivates a shift."""
    client_ip = get_client_ip(request)
    AdminService.set_shift_status(
        shift_id=id,
        is_active=payload.is_active,
        admin=admin,
        ip_address=client_ip,
    )
    action_text = "activated" if payload.is_active else "deactivated"
    return {"success": True, "message": f"Shift {action_text} successfully."}


@router.delete("/shifts/{id}", status_code=status.HTTP_200_OK)
async def delete_shift(
    id: int,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Safely deletes an unused shift. Blocks deletion if historical shift logs reference it."""
    client_ip = get_client_ip(request)
    return AdminService.delete_shift(
        shift_id=id,
        admin=admin,
        ip_address=client_ip,
    )


# -----------------------------------------------------------------------------
# Comments & Audit Logs
# -----------------------------------------------------------------------------
@router.post("/shift-logs/{id}/comments", status_code=status.HTTP_201_CREATED)
async def add_admin_comment(
    id: int,
    payload: AdminCommentCreate,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Attaches an administrative supervisory note to a shift log."""
    client_ip = get_client_ip(request)
    comment_id = AdminService.add_comment(
        shift_log_id=id,
        comment_text=payload.comment_text,
        admin=admin,
        ip_address=client_ip,
    )
    return {"success": True, "comment_id": comment_id, "message": "Comment added successfully."}


@router.get("/audit-logs", response_model=AuditLogListResponse)
async def list_audit_logs(
    entity_type: Optional[str] = Query(None, description="Filter by entity type (shift_log, user, comment, auth, handover)"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=100, description="Items per page"),
    admin: dict = Depends(require_admin),
):
    """Queries immutable audit logs for regulatory and operational inspection."""
    return AdminService.list_audit_logs(
        entity_type=entity_type,
        page=page,
        page_size=page_size,
    )
