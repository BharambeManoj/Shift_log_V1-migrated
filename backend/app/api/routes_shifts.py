"""Shifts API Router

Provides endpoints for shifts retrieval across the application.
"""
from typing import List
from fastapi import APIRouter, Depends
from ..services.admin_service import AdminService
from ..schemas.admin import ShiftResponse
from .deps import get_current_user

router = APIRouter(prefix="/api/shifts", tags=["Shifts"])


@router.get("", response_model=List[ShiftResponse])
async def list_active_shifts(
    current_user: dict = Depends(get_current_user)
):
    """Returns all active shifts from the database."""
    return AdminService.list_shifts(active_only=True)
