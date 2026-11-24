"""Department and Shift Endpoints Router"""
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status
from ..database.connection import get_db_connection
from ..repositories.department_repo import DepartmentRepository
from ..repositories.user_repo import UserRepository
from ..schemas.shift_log import DepartmentResponse
from ..schemas.admin import MainDepartmentResponse, SubDepartmentResponse, ShiftResponse
from ..schemas.auth import UserProfileResponse

from .deps import get_current_user

router = APIRouter(prefix="/api/departments", tags=["Departments"])


@router.get("", response_model=List[DepartmentResponse])
async def list_active_departments(
    current_user: dict = Depends(get_current_user)
):
    """Returns the list of active operational departments."""
    with get_db_connection() as conn:
        rows = DepartmentRepository.list_active(conn)
        return [DepartmentResponse(**dict(r)) for r in rows]


@router.get("/main-departments", response_model=List[MainDepartmentResponse])
async def list_active_main_departments(
    current_user: dict = Depends(get_current_user)
):
    """Returns all active Main Departments."""
    with get_db_connection() as conn:
        rows = DepartmentRepository.list_main_departments(conn, active_only=True)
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


@router.get("/sub-departments", response_model=List[SubDepartmentResponse])
async def list_active_sub_departments(
    main_department_id: Optional[int] = Query(None, description="Optional Main Department filter"),
    current_user: dict = Depends(get_current_user)
):
    """Returns all active Sub-Departments, optionally filtered by Main Department."""
    with get_db_connection() as conn:
        rows = DepartmentRepository.list_sub_departments(conn, main_department_id=main_department_id, active_only=True)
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


@router.get("/my-sub-departments", response_model=List[SubDepartmentResponse])
async def list_my_sub_departments(
    current_user: dict = Depends(get_current_user)
):
    """Returns all active Sub-Departments accessible to the authenticated supervisor based on their Main Department."""
    main_dept_id = current_user.get("main_department_id") or current_user.get("department_id")
    with get_db_connection() as conn:
        if current_user.get("role") == "admin":
            rows = DepartmentRepository.list_sub_departments(conn, active_only=True)
        elif main_dept_id:
            rows = DepartmentRepository.list_sub_departments(conn, main_department_id=main_dept_id, active_only=True)
        else:
            rows = []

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


@router.get("/{department_id}/supervisors", response_model=List[UserProfileResponse])
async def list_department_supervisors(
    department_id: int,
    current_user: dict = Depends(get_current_user)
):
    """Returns the list of active supervisors in the specified department or main department."""
    with get_db_connection() as conn:
        rows = UserRepository.get_supervisors_by_department(conn, department_id)
        return [
            UserProfileResponse(
                id=r["id"],
                username=r["username"],
                full_name=r["full_name"],
                role=r["role"],
                department_id=r["department_id"],
                department_name=r.get("department_name"),
                department_code=r.get("department_code"),
                main_department_id=r.get("main_department_id"),
                main_department_name=r.get("main_department_name"),
                is_active=bool(r["is_active"]),
            )
            for r in rows
        ]
