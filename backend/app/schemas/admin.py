"""Admin Dashboard & Management Schemas

Defines Pydantic models for analytics metrics, supervisor provisioning,
administrative comments, and audit log inspection.
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator, model_validator, ConfigDict


class DepartmentMetric(BaseModel):
    department_id: int
    department_name: str
    department_code: str
    total_logs: int
    achieved_count: int
    unachieved_count: int
    pending_handovers: int


class ShiftMetric(BaseModel):
    shift_type: str
    total_logs: int
    achieved_count: int
    unachieved_count: int


class AdminDashboardStats(BaseModel):
    total_logs: int
    achieved_count: int
    unachieved_count: int
    pending_handovers_count: int
    achievement_rate_pct: float
    total_supervisors: int
    active_supervisors: int
    departments: List[DepartmentMetric]
    shifts: List[ShiftMetric]


class SupervisorCreateRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=10, max_length=128)
    main_department_id: Optional[int] = Field(None, gt=0)
    department_id: Optional[int] = Field(None, gt=0)

    @field_validator("username")
    @classmethod
    def clean_username(cls, v: str) -> str:
        clean = v.strip().lower()
        if not clean:
            raise ValueError("Username cannot be empty.")
        return clean

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, v: str) -> str:
        clean = v.strip()
        if not clean:
            raise ValueError("Full name cannot be empty.")
        return clean

    @model_validator(mode="after")
    def validate_dept_assignment(self) -> "SupervisorCreateRequest":
        if not self.main_department_id and not self.department_id:
            raise ValueError("Main Department selection is mandatory for Supervisor registration.")
        if not self.main_department_id:
            self.main_department_id = self.department_id
        return self


class AdminCreateRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=10, max_length=128)

    @field_validator("username")
    @classmethod
    def clean_username(cls, v: str) -> str:
        clean = v.strip().lower()
        if not clean:
            raise ValueError("Username cannot be empty.")
        return clean

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, v: str) -> str:
        clean = v.strip()
        if not clean:
            raise ValueError("Full name cannot be empty.")
        return clean


class PasswordResetRequest(BaseModel):
    new_password: str = Field(..., min_length=10, max_length=128)


class MainDepartmentCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    description: Optional[str] = Field(None, max_length=1000)

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        clean = v.strip()
        if not clean:
            raise ValueError("Department name cannot be empty.")
        return clean


class MainDepartmentUpdate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    description: Optional[str] = Field(None, max_length=1000)

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        clean = v.strip()
        if not clean:
            raise ValueError("Department name cannot be empty.")
        return clean


class MainDepartmentResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    is_active: bool
    created_at: str
    updated_at: Optional[str] = None
    sub_departments_count: Optional[int] = 0


class SubDepartmentCreate(BaseModel):
    main_department_id: int = Field(..., gt=0)
    name: str = Field(..., min_length=2, max_length=150)
    description: Optional[str] = Field(None, max_length=1000)

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        clean = v.strip()
        if not clean:
            raise ValueError("Sub-Department name cannot be empty.")
        return clean


class SubDepartmentUpdate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    description: Optional[str] = Field(None, max_length=1000)

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        clean = v.strip()
        if not clean:
            raise ValueError("Sub-Department name cannot be empty.")
        return clean


class SubDepartmentResponse(BaseModel):
    id: int
    main_department_id: int
    main_department_name: Optional[str] = None
    name: str
    description: Optional[str] = None
    is_active: bool
    created_at: str
    updated_at: Optional[str] = None


class ShiftCreate(BaseModel):
    shift_name: str = Field(..., min_length=2, max_length=100)
    shift_code: str = Field(..., min_length=1, max_length=10)
    start_time: str = Field(..., pattern=r"^\d{2}:\d{2}$")
    end_time: str = Field(..., pattern=r"^\d{2}:\d{2}$")


class ShiftUpdate(BaseModel):
    shift_name: str = Field(..., min_length=2, max_length=100)
    shift_code: str = Field(..., min_length=1, max_length=10)
    start_time: str = Field(..., pattern=r"^\d{2}:\d{2}$")
    end_time: str = Field(..., pattern=r"^\d{2}:\d{2}$")


class ShiftResponse(BaseModel):
    id: int
    shift_name: str
    shift_code: str
    start_time: str
    end_time: str
    is_active: bool
    created_at: str
    updated_at: Optional[str] = None
    historical_logs_count: int = 0


class SupervisorStatusRequest(BaseModel):
    is_active: bool


class AdminCommentCreate(BaseModel):
    comment_text: str = Field(..., min_length=2, max_length=2000)

    @field_validator("comment_text")
    @classmethod
    def clean_comment_text(cls, v: str) -> str:
        clean = v.strip()
        if not clean:
            raise ValueError("Comment text cannot be empty.")
        return clean


class AuditLogItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    entity_type: str
    entity_id: int
    action: str
    actor_user_id: Optional[int] = None
    actor_username: str
    ip_address: Optional[str] = None
    previous_state: Optional[str] = None
    new_state: Optional[str] = None
    timestamp: str


class AuditLogListResponse(BaseModel):
    items: List[AuditLogItem]
    total: int
    page: int
    page_size: int
