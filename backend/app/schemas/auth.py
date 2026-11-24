"""Authentication Pydantic Validation Schemas

Enforces input validation and strictly excludes sensitive password hashes from responses.
"""
from typing import Optional
from pydantic import BaseModel, Field, field_validator, ConfigDict


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=50, description="Login username")
    password: str = Field(..., min_length=1, max_length=128, description="Login password")

    @field_validator("username")
    @classmethod
    def clean_username(cls, v: str) -> str:
        clean = v.strip().lower()
        if not clean:
            raise ValueError("Username cannot be whitespace only.")
        return clean


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    full_name: str
    role: str
    department_id: Optional[int] = None
    department_name: Optional[str] = None
    department_code: Optional[str] = None
    main_department_id: Optional[int] = None
    main_department_name: Optional[str] = None
    is_active: bool


class AuthSuccessResponse(BaseModel):
    success: bool = True
    user: UserProfileResponse
    message: str = "Authentication successful"


class LogoutResponse(BaseModel):
    success: bool = True
    message: str = "Logged out successfully"
