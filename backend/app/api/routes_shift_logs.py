"""Shift Log Endpoints Router

Provides supervisor and admin APIs for shift logs, handovers, and acknowledgements.
"""
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Request, Response, Depends, Query, Body, status
from ..schemas.shift_log import (
    ShiftLogCreate,
    ShiftLogUpdate,
    ShiftLogDetailResponse,
    ShiftLogListResponse,
    HandoverPendingItem,
    HandoverAcknowledgeRequest,
    TodayShiftsResponse,
)
from ..services.shift_service import ShiftService
from .deps import get_current_user, require_supervisor, get_client_ip

router = APIRouter(prefix="/api/shift-logs", tags=["Shift Logs"])


@router.get("", response_model=ShiftLogListResponse)
async def list_shift_logs(
    department_id: Optional[int] = Query(None, description="Filter by department ID"),
    shift_date: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}-\d{2}$", description="Filter by shift date YYYY-MM-DD"),
    before_date: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}-\d{2}$", description="Filter logs strictly before date YYYY-MM-DD"),
    shift_type: Optional[str] = Query(None, pattern=r"^(first|second|third)$", description="Filter by shift type"),
    target_outcome: Optional[str] = Query(None, pattern=r"^(achieved|not_achieved)$", description="Filter by target outcome"),
    supervisor_id: Optional[int] = Query(None, description="Filter by supervisor ID"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: dict = Depends(get_current_user),
):
    """Retrieves paginated shift logs with multi-factor filtering."""
    return ShiftService.list_shift_logs(
        current_user=current_user,
        department_id=department_id,
        shift_date=shift_date,
        before_date=before_date,
        shift_type=shift_type,
        target_outcome=target_outcome,
        supervisor_id=supervisor_id,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=ShiftLogDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_shift_log(
    payload: ShiftLogCreate,
    request: Request,
    current_user: dict = Depends(require_supervisor),
):
    """Creates a new shift log. Restricted to supervisors. Authenticated identity is used."""
    client_ip = get_client_ip(request)
    return ShiftService.create_shift_log(
        data=payload,
        supervisor=current_user,
        ip_address=client_ip,
    )


@router.get("/my-pending-notifications")
async def get_my_pending_notifications(
    current_user: dict = Depends(get_current_user),
):
    """Retrieves unacknowledged shift logs assigned to the current supervisor."""
    return ShiftService.get_my_pending_notifications(supervisor_id=current_user["id"])


@router.get("/pending-handover", response_model=List[HandoverPendingItem])
async def get_pending_handovers(
    department_id: int = Query(..., gt=0, description="Department ID to query pending handovers for"),
    current_user: dict = Depends(get_current_user),
):
    """Retrieves unresolved, unachieved shift items pending handover acknowledgement."""
    return ShiftService.get_pending_handovers(department_id=department_id)


@router.get("/today", response_model=TodayShiftsResponse)
async def get_today_shifts(
    shift_date: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}-\d{2}$", description="Optional business date override YYYY-MM-DD"),
    main_department_id: Optional[int] = Query(None, description="Filter by main department ID"),
    sub_department_id: Optional[int] = Query(None, description="Filter by sub-department ID"),
    supervisor_id: Optional[int] = Query(None, description="Filter by supervisor ID"),
    target_outcome: Optional[str] = Query(None, pattern=r"^(achieved|not_achieved)$", description="Filter by target outcome"),
    search: Optional[str] = Query(None, description="Search term across supervisors, descriptions, and PIC"),
    current_user: dict = Depends(get_current_user),
):
    """Retrieves Today's Shift Logs across exactly 3 cards (First A, Second B, Third C) with KPIs, assignment info, and multi-factor filtering."""
    return ShiftService.get_today_shifts(
        current_user=current_user,
        target_date=shift_date,
        main_department_id=main_department_id,
        sub_department_id=sub_department_id,
        supervisor_id=supervisor_id,
        target_outcome=target_outcome,
        search=search,
    )


@router.get("/{id}", response_model=ShiftLogDetailResponse)
async def get_shift_log_detail(
    id: int,
    current_user: dict = Depends(get_current_user),
):
    """Returns complete details of a specific shift log including comments and acknowledgements."""
    return ShiftService.get_shift_log_detail(log_id=id, current_user=current_user)


@router.put("/{id}", response_model=ShiftLogDetailResponse)
async def update_shift_log(
    id: int,
    payload: ShiftLogUpdate,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    """Updates an existing shift log before acknowledgement. Permitted for Admin or authorized supervisor."""
    client_ip = get_client_ip(request)
    return ShiftService.update_shift_log(
        log_id=id,
        data=payload,
        current_user=current_user,
        ip_address=client_ip,
    )


@router.post("/{id}/acknowledge", status_code=status.HTTP_200_OK)
async def acknowledge_handover(
    id: int,
    payload: HandoverAcknowledgeRequest,
    request: Request,
    current_user: dict = Depends(require_supervisor),
):
    """Formally acknowledges and accepts pending handover items from a prior shift."""
    client_ip = get_client_ip(request)
    ShiftService.acknowledge_handover_standalone(
        source_log_id=id,
        acknowledging_log_id=payload.acknowledging_shift_log_id,
        notes=payload.notes,
        supervisor=current_user,
        ip_address=client_ip,
    )
    return {"success": True, "message": "Handover acknowledged successfully."}


@router.post("/{id}/email-eml", status_code=status.HTTP_200_OK)
async def download_shift_log_eml(
    id: int,
    payload: Optional[Dict[str, Any]] = Body(default=None),
    current_user: dict = Depends(get_current_user),
):
    """Generates and returns a downloadable .eml file containing the Bosch dark HTML email."""
    logo_png_b64 = payload.get("logo_png_base64") if payload else None
    to_raw = payload.get("to") if payload else None
    cc_raw = payload.get("cc") if payload else None

    to_list = to_raw if isinstance(to_raw, list) else ([to_raw] if isinstance(to_raw, str) and to_raw.strip() else None)
    cc_list = cc_raw if isinstance(cc_raw, list) else ([cc_raw] if isinstance(cc_raw, str) and cc_raw.strip() else None)

    eml_bytes, filename = ShiftService.generate_shift_log_eml(
        log_id=id,
        current_user=current_user,
        logo_png_base64=logo_png_b64,
        to_recipients=to_list,
        cc_recipients=cc_list,
    )
    return Response(
        content=eml_bytes,
        media_type="message/rfc822",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Content-Type-Options": "nosniff",
        },
    )
