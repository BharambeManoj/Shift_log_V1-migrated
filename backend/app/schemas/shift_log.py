"""Pydantic Schemas for Shift Logs, Departments, Shifts, & KPI Logging

Implements strict server-side validation for multi-KPI shift logs, automatic outcome calculation,
conditional non-achievement fields, and department hierarchy.
"""
from typing import Optional, List
from pydantic import BaseModel, Field, model_validator


def calculate_kpi_outcome(target: float, actual: float, direction: str) -> str:
    """Calculates KPI achievement status according to measurement direction.
    
    A. Higher Is Better: Actual >= Target -> achieved, else not_achieved
    B. Lower Is Better: Actual <= Target -> achieved, else not_achieved
    """
    if direction == "lower_is_better":
        return "achieved" if actual <= target else "not_achieved"
    else:  # higher_is_better
        return "achieved" if actual >= target else "not_achieved"


class DepartmentResponse(BaseModel):
    id: int
    name: str
    code: Optional[str] = None
    description: Optional[str] = None
    created_at: Optional[str] = None


class KpiInput(BaseModel):
    kpi_name: Optional[str] = Field("", max_length=255)
    target_value: Optional[float] = None
    actual_value: Optional[float] = None
    measurement_direction: str = Field("higher_is_better", pattern=r"^(higher_is_better|lower_is_better)$")
    target_outcome: Optional[str] = None
    reason_not_achieved: Optional[str] = Field(None, max_length=2000)
    corrective_action: Optional[str] = Field(None, max_length=2000)
    responsible_person: Optional[str] = Field(None, max_length=200)
    target_completion_date: Optional[str] = Field(None, max_length=50)
    next_shift_instructions: Optional[str] = Field(None, max_length=2000)

    @model_validator(mode="after")
    def calculate_and_validate(self) -> "KpiInput":
        self.kpi_name = (self.kpi_name or "").strip() or "General KPI"
        if self.target_value is not None and self.actual_value is not None:
            self.target_outcome = calculate_kpi_outcome(
                self.target_value, self.actual_value, self.measurement_direction
            )
        else:
            self.target_outcome = "achieved"
        if self.target_outcome == "not_achieved":
            self.reason_not_achieved = (self.reason_not_achieved or "").strip() or None
            if not self.corrective_action or not self.corrective_action.strip():
                self.corrective_action = (self.next_shift_instructions or "").strip() or None
            else:
                self.corrective_action = self.corrective_action.strip()
            self.responsible_person = (self.responsible_person or "").strip() or None
            self.target_completion_date = (self.target_completion_date or "").strip() or None
            if not self.next_shift_instructions:
                self.next_shift_instructions = self.corrective_action
        else:
            self.reason_not_achieved = None
            self.corrective_action = None
            self.responsible_person = None
            self.target_completion_date = None
            self.next_shift_instructions = None
        return self


class KpiItem(BaseModel):
    id: Optional[int] = None
    shift_log_id: Optional[int] = None
    task_order: int = 1
    kpi_name: str
    target_value: Optional[float] = None
    actual_value: Optional[float] = None
    measurement_direction: str = "higher_is_better"
    target_outcome: str
    reason_not_achieved: Optional[str] = None
    corrective_action: Optional[str] = None
    responsible_person: Optional[str] = None
    target_completion_date: Optional[str] = None
    next_shift_instructions: Optional[str] = None
    task_description: Optional[str] = None
    target_description: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class ShiftTaskInput(BaseModel):
    task_description: str = Field(..., min_length=3, max_length=2000)
    target_description: str = Field(..., min_length=3, max_length=2000)
    target_outcome: str = Field(..., pattern=r"^(achieved|not_achieved)$")
    reason_not_achieved: Optional[str] = Field(None, max_length=2000)
    responsible_person: Optional[str] = Field(None, max_length=200)
    next_shift_instructions: Optional[str] = Field(None, max_length=2000)

    @model_validator(mode="after")
    def validate_task_conditional_fields(self) -> "ShiftTaskInput":
        if self.target_outcome == "not_achieved":
            missing = []
            if not self.reason_not_achieved or not self.reason_not_achieved.strip():
                missing.append("reason_not_achieved")
            if not self.responsible_person or not self.responsible_person.strip():
                missing.append("responsible_person")
            if not self.next_shift_instructions or not self.next_shift_instructions.strip():
                missing.append("next_shift_instructions")
            if missing:
                raise ValueError(
                    f"When a task's target_outcome is 'not_achieved', the following fields are mandatory: {', '.join(missing)}"
                )
        else:
            self.reason_not_achieved = None
            self.responsible_person = None
            self.next_shift_instructions = None
        return self


class ShiftTaskItem(BaseModel):
    id: int
    shift_log_id: int
    task_order: int
    task_description: str
    target_description: str
    target_outcome: str
    reason_not_achieved: Optional[str] = None
    responsible_person: Optional[str] = None
    next_shift_instructions: Optional[str] = None
    created_at: str
    updated_at: str


class ShiftLogCreate(BaseModel):
    department_id: Optional[int] = Field(None, gt=0)
    sub_department_id: Optional[int] = Field(None, gt=0)
    shift_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$", description="YYYY-MM-DD")
    shift_type: Optional[str] = Field(None, pattern=r"^(first|second|third)$")
    shift_id: Optional[int] = Field(None, gt=0)
    briefing_summary: Optional[str] = Field("", max_length=2000)

    # Multi-KPI list (primary)
    kpis: Optional[List[KpiInput]] = None

    # Multi-task list (legacy fallback)
    tasks: Optional[List[ShiftTaskInput]] = None

    # Legacy single-task fields
    task_description: Optional[str] = Field(None, max_length=2000)
    target_description: Optional[str] = Field(None, max_length=2000)
    target_outcome: Optional[str] = Field(None, pattern=r"^(achieved|not_achieved)$")
    reason_not_achieved: Optional[str] = Field(None, max_length=2000)
    responsible_person: Optional[str] = Field(None, max_length=200)
    next_shift_instructions: Optional[str] = Field(None, max_length=2000)

    # Designated supervisor in the same department to acknowledge this shift log
    acknowledge_to_supervisor_id: Optional[int] = Field(None, gt=0)

    # Optional acknowledgement of prior shift
    acknowledge_prior_log_id: Optional[int] = Field(None, gt=0)
    acknowledgement_notes: Optional[str] = Field(None, max_length=1000)

    @model_validator(mode="after")
    def normalize_kpis_and_tasks(self) -> "ShiftLogCreate":
        if not self.department_id and not self.sub_department_id:
            raise ValueError("Sub-Department ID or Department ID is mandatory.")
        if not self.department_id and self.sub_department_id:
            self.department_id = self.sub_department_id
        if not self.sub_department_id and self.department_id:
            self.sub_department_id = self.department_id

        if not self.shift_type and self.shift_id:
            mapping = {1: "first", 2: "second", 3: "third"}
            self.shift_type = mapping.get(self.shift_id, "first")
        elif not self.shift_type:
            self.shift_type = "first"

        if self.kpis and len(self.kpis) > 0:
            unachieved_kpis = [k for k in self.kpis if k.target_outcome == "not_achieved"]
            if unachieved_kpis:
                self.target_outcome = "not_achieved"
                self.reason_not_achieved = " | ".join(k.reason_not_achieved.strip() for k in unachieved_kpis if k.reason_not_achieved)
                self.responsible_person = ", ".join(dict.fromkeys(k.responsible_person.strip() for k in unachieved_kpis if k.responsible_person))
                self.next_shift_instructions = " | ".join(k.corrective_action.strip() for k in unachieved_kpis if k.corrective_action)
            else:
                self.target_outcome = "achieved"
                self.reason_not_achieved = None
                self.responsible_person = None
                self.next_shift_instructions = None

            self.task_description = " | ".join(f"[{i+1}] {k.kpi_name} (Target: {k.target_value}, Actual: {k.actual_value})" for i, k in enumerate(self.kpis))
            self.target_description = " | ".join(f"[{i+1}] {k.kpi_name} → {k.target_outcome.replace('_', ' ').title()}" for i, k in enumerate(self.kpis))
            
            # Populate tasks for backward compatibility
            self.tasks = [
                ShiftTaskInput(
                    task_description=f"{k.kpi_name} (Target: {k.target_value}, Actual: {k.actual_value})",
                    target_description=f"{k.measurement_direction}: Target {k.target_value}",
                    target_outcome=k.target_outcome,
                    reason_not_achieved=k.reason_not_achieved,
                    responsible_person=k.responsible_person,
                    next_shift_instructions=k.corrective_action or k.next_shift_instructions,
                )
                for k in self.kpis
            ]
        elif self.tasks and len(self.tasks) > 0:
            unachieved = [t for t in self.tasks if t.target_outcome == "not_achieved"]
            if unachieved:
                self.target_outcome = "not_achieved"
                self.reason_not_achieved = " | ".join(f"{t.reason_not_achieved.strip()}" for t in unachieved if t.reason_not_achieved)
                self.responsible_person = ", ".join(dict.fromkeys(t.responsible_person.strip() for t in unachieved if t.responsible_person))
                self.next_shift_instructions = " | ".join(f"{t.next_shift_instructions.strip()}" for t in unachieved if t.next_shift_instructions)
            else:
                self.target_outcome = "achieved"
                self.reason_not_achieved = None
                self.responsible_person = None
                self.next_shift_instructions = None

            self.task_description = " | ".join(f"[{i+1}] {t.task_description.strip()}" for i, t in enumerate(self.tasks))
            self.target_description = " | ".join(f"[{i+1}] {t.target_description.strip()}" for i, t in enumerate(self.tasks))

            # Populate kpis
            self.kpis = [
                KpiInput(
                    kpi_name=t.task_description,
                    target_value=100.0,
                    actual_value=100.0 if t.target_outcome == "achieved" else 50.0,
                    measurement_direction="higher_is_better",
                    target_outcome=t.target_outcome,
                    reason_not_achieved=t.reason_not_achieved,
                    corrective_action=t.next_shift_instructions,
                    responsible_person=t.responsible_person,
                    target_completion_date="Next Shift",
                    next_shift_instructions=t.next_shift_instructions,
                )
                for t in self.tasks
            ]
        else:
            if not self.task_description and not self.target_description and not self.target_outcome:
                self.target_outcome = "achieved"
                self.task_description = "General Shift Log"
                self.target_description = "Recorded"
                self.tasks = []
                self.kpis = []
                return self

            if not self.task_description or len(self.task_description.strip()) < 3:
                raise ValueError("At least one KPI with valid name, target, and actual value is required.")
            if not self.target_description or len(self.target_description.strip()) < 3:
                raise ValueError("Target description is required.")
            if not self.target_outcome:
                raise ValueError("target_outcome is required.")

            single_task = ShiftTaskInput(
                task_description=self.task_description,
                target_description=self.target_description,
                target_outcome=self.target_outcome,
                reason_not_achieved=self.reason_not_achieved,
                responsible_person=self.responsible_person,
                next_shift_instructions=self.next_shift_instructions,
            )
            self.tasks = [single_task]
            self.kpis = [
                KpiInput(
                    kpi_name=self.task_description,
                    target_value=100.0,
                    actual_value=100.0 if self.target_outcome == "achieved" else 50.0,
                    measurement_direction="higher_is_better",
                    target_outcome=self.target_outcome,
                    reason_not_achieved=self.reason_not_achieved,
                    corrective_action=self.next_shift_instructions,
                    responsible_person=self.responsible_person,
                    target_completion_date="Next Shift",
                    next_shift_instructions=self.next_shift_instructions,
                )
            ]
        return self


class ShiftLogUpdate(BaseModel):
    briefing_summary: Optional[str] = Field("", max_length=2000)
    kpis: Optional[List[KpiInput]] = None
    tasks: Optional[List[ShiftTaskInput]] = None

    task_description: Optional[str] = Field(None, max_length=2000)
    target_description: Optional[str] = Field(None, max_length=2000)
    target_outcome: Optional[str] = Field(None, pattern=r"^(achieved|not_achieved)$")
    reason_not_achieved: Optional[str] = Field(None, max_length=2000)
    responsible_person: Optional[str] = Field(None, max_length=200)
    next_shift_instructions: Optional[str] = Field(None, max_length=2000)
    acknowledge_to_supervisor_id: Optional[int] = Field(None, gt=0)

    @model_validator(mode="after")
    def normalize_kpis_and_tasks(self) -> "ShiftLogUpdate":
        if self.kpis and len(self.kpis) > 0:
            unachieved_kpis = [k for k in self.kpis if k.target_outcome == "not_achieved"]
            if unachieved_kpis:
                self.target_outcome = "not_achieved"
                self.reason_not_achieved = " | ".join(k.reason_not_achieved.strip() for k in unachieved_kpis if k.reason_not_achieved)
                self.responsible_person = ", ".join(dict.fromkeys(k.responsible_person.strip() for k in unachieved_kpis if k.responsible_person))
                self.next_shift_instructions = " | ".join(k.corrective_action.strip() for k in unachieved_kpis if k.corrective_action)
            else:
                self.target_outcome = "achieved"
                self.reason_not_achieved = None
                self.responsible_person = None
                self.next_shift_instructions = None

            self.task_description = " | ".join(f"[{i+1}] {k.kpi_name} (Target: {k.target_value}, Actual: {k.actual_value})" for i, k in enumerate(self.kpis))
            self.target_description = " | ".join(f"[{i+1}] {k.kpi_name} → {k.target_outcome.replace('_', ' ').title()}" for i, k in enumerate(self.kpis))
            self.tasks = [
                ShiftTaskInput(
                    task_description=f"{k.kpi_name} (Target: {k.target_value}, Actual: {k.actual_value})",
                    target_description=f"{k.measurement_direction}: Target {k.target_value}",
                    target_outcome=k.target_outcome,
                    reason_not_achieved=k.reason_not_achieved,
                    responsible_person=k.responsible_person,
                    next_shift_instructions=k.corrective_action or k.next_shift_instructions,
                )
                for k in self.kpis
            ]
        elif self.tasks and len(self.tasks) > 0:
            unachieved = [t for t in self.tasks if t.target_outcome == "not_achieved"]
            if unachieved:
                self.target_outcome = "not_achieved"
                self.reason_not_achieved = " | ".join(f"{t.reason_not_achieved.strip()}" for t in unachieved if t.reason_not_achieved)
                self.responsible_person = ", ".join(dict.fromkeys(t.responsible_person.strip() for t in unachieved if t.responsible_person))
                self.next_shift_instructions = " | ".join(f"{t.next_shift_instructions.strip()}" for t in unachieved if t.next_shift_instructions)
            else:
                self.target_outcome = "achieved"
                self.reason_not_achieved = None
                self.responsible_person = None
                self.next_shift_instructions = None

            self.task_description = " | ".join(f"[{i+1}] {t.task_description.strip()}" for i, t in enumerate(self.tasks))
            self.target_description = " | ".join(f"[{i+1}] {t.target_description.strip()}" for i, t in enumerate(self.tasks))
            self.kpis = [
                KpiInput(
                    kpi_name=t.task_description,
                    target_value=100.0,
                    actual_value=100.0 if t.target_outcome == "achieved" else 50.0,
                    measurement_direction="higher_is_better",
                    target_outcome=t.target_outcome,
                    reason_not_achieved=t.reason_not_achieved,
                    corrective_action=t.next_shift_instructions,
                    responsible_person=t.responsible_person,
                    target_completion_date="Next Shift",
                    next_shift_instructions=t.next_shift_instructions,
                )
                for t in self.tasks
            ]
        return self


class AdminCommentItem(BaseModel):
    id: int
    admin_id: int
    admin_username: str
    admin_name: str
    comment_text: str
    created_at: str


class HandoverAcknowledgementItem(BaseModel):
    id: int
    source_shift_log_id: int
    acknowledging_shift_log_id: Optional[int] = None
    acknowledged_by_supervisor_id: int
    supervisor_name: str
    acknowledged_at: str
    acknowledgement_notes: Optional[str] = None


class ShiftLogDetailResponse(BaseModel):
    id: int
    log_id: Optional[str] = None
    department_id: int
    department_name: str
    department_code: Optional[str] = None
    sub_department_id: Optional[int] = None
    sub_department_name: Optional[str] = None
    main_department_id: Optional[int] = None
    main_department_name: Optional[str] = None
    shift_id: Optional[int] = None
    shift_name: Optional[str] = None
    shift_code: Optional[str] = None
    shift_date: str
    shift_type: str
    supervisor_id: int
    supervisor_username: str
    supervisor_name: str
    task_description: str
    target_description: str
    briefing_summary: str
    target_outcome: str
    reason_not_achieved: Optional[str] = None
    responsible_person: Optional[str] = None
    next_shift_instructions: Optional[str] = None
    handover_status: str
    acknowledge_to_supervisor_id: Optional[int] = None
    acknowledge_to_name: Optional[str] = None
    acknowledged_by_supervisor_id: Optional[int] = None
    acknowledged_by_name: Optional[str] = None
    acknowledged_at: Optional[str] = None
    created_at: str
    updated_at: str
    tasks: List[ShiftTaskItem] = []
    kpis: List[KpiItem] = []
    comments: List[AdminCommentItem] = []
    acknowledgements: List[HandoverAcknowledgementItem] = []


class ShiftLogListItem(BaseModel):
    id: int
    log_id: Optional[str] = None
    department_id: int
    department_name: str
    department_code: Optional[str] = None
    sub_department_id: Optional[int] = None
    sub_department_name: Optional[str] = None
    main_department_id: Optional[int] = None
    main_department_name: Optional[str] = None
    shift_id: Optional[int] = None
    shift_name: Optional[str] = None
    shift_code: Optional[str] = None
    shift_date: str
    shift_type: str
    supervisor_id: int
    supervisor_name: str
    task_description: str
    target_description: str
    target_outcome: str
    handover_status: str
    acknowledge_to_supervisor_id: Optional[int] = None
    acknowledge_to_name: Optional[str] = None
    acknowledged_by_supervisor_id: Optional[int] = None
    acknowledged_by_name: Optional[str] = None
    acknowledged_at: Optional[str] = None
    task_count: int = 1
    kpis: List[KpiItem] = []
    created_at: str


class ShiftLogListResponse(BaseModel):
    items: List[ShiftLogListItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class HandoverPendingItem(BaseModel):
    id: int
    log_id: Optional[str] = None
    department_id: int
    department_name: str
    department_code: Optional[str] = None
    sub_department_id: Optional[int] = None
    sub_department_name: Optional[str] = None
    shift_date: str
    shift_type: str
    shift_id: Optional[int] = None
    shift_name: Optional[str] = None
    shift_code: Optional[str] = None
    supervisor_id: int
    supervisor_name: str
    task_description: str
    target_description: str
    reason_not_achieved: Optional[str] = None
    responsible_person: Optional[str] = None
    next_shift_instructions: Optional[str] = None
    kpis: List[KpiItem] = []
    created_at: str


class HandoverAcknowledgeRequest(BaseModel):
    acknowledging_shift_log_id: Optional[int] = Field(None, description="Optional ID of current shift log")
    notes: Optional[str] = Field(None, max_length=1000)


class TodayShiftKpiItem(BaseModel):
    id: Optional[int] = None
    kpi_name: str
    target_value: float
    actual_value: float
    measurement_direction: str = "higher_is_better"
    outcome: str  # "achieved" or "not_achieved"
    reason_not_achieved: Optional[str] = None
    corrective_action: Optional[str] = None
    target_completion_date: Optional[str] = None
    responsible_person: Optional[str] = None


class TodayShiftRecordItem(BaseModel):
    id: int
    log_id: Optional[str] = None
    supervisor_id: int
    supervisor_name: str
    supervisor_username: Optional[str] = None
    sub_department_id: Optional[int] = None
    sub_department_name: Optional[str] = None
    main_department_id: Optional[int] = None
    main_department_name: Optional[str] = None
    department_id: Optional[int] = None
    department_name: Optional[str] = None
    responsible_person: Optional[str] = None
    briefing_summary: Optional[str] = None
    target_outcome: str
    reason_not_achieved: Optional[str] = None
    next_shift_instructions: Optional[str] = None
    handover_status: str
    acknowledge_to_supervisor_id: Optional[int] = None
    acknowledge_to_name: Optional[str] = None
    acknowledged_by_supervisor_id: Optional[int] = None
    acknowledged_by_name: Optional[str] = None
    next_supervisor_name: Optional[str] = None
    kpis: List[TodayShiftKpiItem] = []
    log_outcome: str = "achieved"  # "achieved" or "not_achieved"


class TodayShiftPerformanceSummary(BaseModel):
    total_kpis: int = 0
    achieved_kpis: int = 0
    unachieved_kpis: int = 0
    overall_outcome: str = "No Logs"  # "Achieved", "Not Achieved", "No Logs"
    total_logs: int = 0
    acknowledgement_status: str = "None"  # "Acknowledged", "Pending", "None"
    next_supervisor_name: Optional[str] = None


class TodayShiftCard(BaseModel):
    shift_name: str
    shift_code: str  # "A", "B", "C"
    shift_type: str  # "first", "second", "third"
    shift_date: str
    start_time: str
    end_time: str
    records: List[TodayShiftRecordItem] = []
    performance_summary: TodayShiftPerformanceSummary


class TodayShiftsResponse(BaseModel):
    date: str
    timezone: str
    shifts: List[TodayShiftCard]
