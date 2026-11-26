"""Shift Log Repository

Handles database operations for shift logs, multiple KPI entries per shift log,
and supervisor acknowledgements.
"""
from typing import List, Optional, Any


class ShiftLogRepository:
    @staticmethod
    def generate_log_id(
        department_code: str,
        shift_date: str,
        shift_type: str,
        row_id: int,
    ) -> str:
        """Generates compact ID: [DEPT]-[YYMMDD]-[SHIFT][ID] (e.g., ASIN-261019-F3)."""
        clean_date = (shift_date or "").replace("-", "")
        if len(clean_date) == 8:
            clean_date = clean_date[2:]
        shift_initial = (shift_type or "F")[0].upper()
        code = (department_code or "DEPT").strip().upper()
        return f"{code}-{clean_date}-{shift_initial}{row_id}"

    @staticmethod
    def get_by_dept_date_shift(
        conn: Any,
        department_id: int,
        shift_date: str,
        shift_type: str,
        sub_department_id: Optional[int] = None,
    ) -> Optional[Any]:
        """Checks if a shift log already exists for the given department/sub-department, date, and shift."""
        if sub_department_id:
            query = """
                SELECT id, log_id, supervisor_id, shift_date, shift_type, sub_department_id, department_id
                FROM shift_logs
                WHERE (sub_department_id = ? OR (sub_department_id IS NULL AND department_id = ?))
                  AND shift_date = ? AND shift_type = ?
                LIMIT 1;
            """
            return conn.execute(query, (sub_department_id, department_id, shift_date, shift_type)).fetchone()
        else:
            query = """
                SELECT id, log_id, supervisor_id, shift_date, shift_type, sub_department_id, department_id
                FROM shift_logs
                WHERE department_id = ? AND shift_date = ? AND shift_type = ?
                LIMIT 1;
            """
            return conn.execute(query, (department_id, shift_date, shift_type)).fetchone()

    @staticmethod
    def create(
        conn: Any,
        department_id: int,
        shift_date: str,
        shift_type: str,
        supervisor_id: int,
        task_description: str,
        target_description: str,
        briefing_summary: str,
        target_outcome: str,
        reason_not_achieved: Optional[str],
        responsible_person: Optional[str],
        next_shift_instructions: Optional[str],
        handover_status: str,
        timestamp: str,
        acknowledge_to_supervisor_id: Optional[int] = None,
        sub_department_id: Optional[int] = None,
        shift_id: Optional[int] = None,
    ) -> int:
        query = """
            INSERT INTO shift_logs (
                department_id, sub_department_id, shift_id, shift_date, shift_type, supervisor_id,
                task_description, target_description, briefing_summary,
                target_outcome, reason_not_achieved, responsible_person,
                next_shift_instructions, handover_status, acknowledge_to_supervisor_id,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """
        cursor = conn.execute(query, (
            department_id,
            sub_department_id or department_id,
            shift_id,
            shift_date,
            shift_type,
            supervisor_id,
            task_description.strip(),
            target_description.strip(),
            briefing_summary.strip(),
            target_outcome,
            reason_not_achieved.strip() if reason_not_achieved else None,
            responsible_person.strip() if responsible_person else None,
            next_shift_instructions.strip() if next_shift_instructions else None,
            handover_status,
            acknowledge_to_supervisor_id,
            timestamp,
            timestamp,
        ))
        row_id = cursor.lastrowid

        dept_row = conn.execute(
            "SELECT code, name FROM departments WHERE id = ?;",
            (department_id,),
        ).fetchone()
        dept_code = dept_row["code"] if dept_row and dept_row.get("code") else (dept_row["name"][:4] if dept_row else "DEPT")

        custom_log_id = ShiftLogRepository.generate_log_id(
            department_code=dept_code,
            shift_date=shift_date,
            shift_type=shift_type,
            row_id=row_id,
        )

        conn.execute(
            "UPDATE shift_logs SET log_id = ? WHERE id = ?;",
            (custom_log_id, row_id),
        )

        return row_id

    @staticmethod
    def replace_tasks_for_log(
        conn: Any,
        shift_log_id: int,
        tasks: List[Any],
        timestamp: str,
    ) -> None:
        """Replaces all KPI/task rows for a given shift_log_id."""
        conn.execute("DELETE FROM shift_log_tasks WHERE shift_log_id = ?;", (shift_log_id,))
        insert_query = """
            INSERT INTO shift_log_tasks (
                shift_log_id, task_order, task_description, target_description,
                target_outcome, reason_not_achieved, responsible_person,
                next_shift_instructions, kpi_name, target_value, actual_value,
                measurement_direction, corrective_action, target_completion_date,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """
        for idx, t in enumerate(tasks, start=1):
            kpi_name = getattr(t, "kpi_name", None) or getattr(t, "task_description", "")
            target_val = getattr(t, "target_value", None)
            actual_val = getattr(t, "actual_value", None)
            direction = getattr(t, "measurement_direction", "higher_is_better")
            corr_action = getattr(t, "corrective_action", None) or getattr(t, "next_shift_instructions", None)
            comp_date = getattr(t, "target_completion_date", None)
            
            task_desc = getattr(t, "task_description", None) or f"{kpi_name} (Target: {target_val}, Actual: {actual_val})"
            target_desc = getattr(t, "target_description", None) or f"{direction}: Target {target_val}"
            outcome = getattr(t, "target_outcome", "achieved")
            reason = getattr(t, "reason_not_achieved", None)
            resp = getattr(t, "responsible_person", None)
            next_inst = getattr(t, "next_shift_instructions", None) or corr_action

            conn.execute(
                insert_query,
                (
                    shift_log_id,
                    idx,
                    task_desc.strip() if task_desc else "",
                    target_desc.strip() if target_desc else "",
                    outcome,
                    reason.strip() if reason else None,
                    resp.strip() if resp else None,
                    next_inst.strip() if next_inst else None,
                    kpi_name.strip() if kpi_name else "",
                    target_val,
                    actual_val,
                    direction,
                    corr_action.strip() if corr_action else None,
                    comp_date.strip() if comp_date else None,
                    timestamp,
                    timestamp,
                ),
            )

    @staticmethod
    def get_tasks_for_log(
        conn: Any,
        log_id: int,
    ) -> List[Any]:
        query = """
            SELECT id, shift_log_id, task_order, task_description, target_description,
                   target_outcome, reason_not_achieved, responsible_person,
                   next_shift_instructions, kpi_name, target_value, actual_value,
                   measurement_direction, corrective_action, target_completion_date,
                   created_at, updated_at
            FROM shift_log_tasks
            WHERE shift_log_id = ?
            ORDER BY task_order ASC, id ASC;
        """
        return conn.execute(query, (log_id,)).fetchall()

    @staticmethod
    def get_by_id(conn: Any, log_id: int) -> Optional[Any]:
        query = """
            SELECT sl.*,
                   d.name as department_name, d.code as department_code,
                   sd.id as sub_department_id, sd.name as sub_department_name,
                   md.id as main_department_id, md.name as main_department_name,
                   sh.id as shift_id, sh.shift_name as shift_name, sh.shift_code as shift_code,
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
            LEFT JOIN shifts sh ON (sl.shift_id = sh.id OR (sl.shift_id IS NULL AND sl.shift_type = CASE sh.shift_code WHEN 'A' THEN 'first' WHEN 'B' THEN 'second' WHEN 'C' THEN 'third' END))
            JOIN users u ON sl.supervisor_id = u.id
            LEFT JOIN users u_ack ON sl.acknowledge_to_supervisor_id = u_ack.id
            LEFT JOIN users u_by ON sl.acknowledged_by_supervisor_id = u_by.id
            WHERE sl.id = ?;
        """
        return conn.execute(query, (log_id,)).fetchone()

    @staticmethod
    def list_logs(
        conn: Any,
        department_id: Optional[int] = None,
        sub_department_id: Optional[int] = None,
        shift_date: Optional[str] = None,
        before_date: Optional[str] = None,
        shift_type: Optional[str] = None,
        target_outcome: Optional[str] = None,
        supervisor_id: Optional[int] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> List[Any]:
        conditions = []
        params = []

        if sub_department_id:
            conditions.append("(sl.sub_department_id = ? OR sl.department_id = ?)")
            params.extend([sub_department_id, sub_department_id])
        elif department_id:
            conditions.append("(sl.department_id = ? OR sl.sub_department_id IN (SELECT id FROM sub_departments WHERE main_department_id = ?))")
            params.extend([department_id, department_id])

        if shift_date:
            conditions.append("sl.shift_date = ?")
            params.append(shift_date)
        if before_date:
            conditions.append("sl.shift_date < ?")
            params.append(before_date)
        if shift_type:
            conditions.append("sl.shift_type = ?")
            params.append(shift_type)
        if target_outcome:
            conditions.append("sl.target_outcome = ?")
            params.append(target_outcome)
        if supervisor_id:
            conditions.append("sl.supervisor_id = ?")
            params.append(supervisor_id)

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        query = f"""
            SELECT sl.id, sl.log_id, sl.department_id, sl.sub_department_id, sl.shift_id,
                   sl.shift_date, sl.shift_type,
                   sl.supervisor_id, sl.task_description, sl.target_description,
                   sl.target_outcome, sl.handover_status,
                   sl.acknowledge_to_supervisor_id,
                   sl.acknowledged_by_supervisor_id,
                   sl.acknowledged_at,
                   sl.created_at,
                   d.name as department_name, d.code as department_code,
                   sd.name as sub_department_name,
                   md.id as main_department_id, md.name as main_department_name,
                   sh.shift_name as shift_name, sh.shift_code as shift_code,
                   u.full_name as supervisor_name,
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
                   ) as acknowledged_by_name,
                   COALESCE((SELECT COUNT(*) FROM shift_log_tasks slt WHERE slt.shift_log_id = sl.id), 1) as task_count
            FROM shift_logs sl
            LEFT JOIN departments d ON sl.department_id = d.id
            LEFT JOIN sub_departments sd ON sl.sub_department_id = sd.id
            LEFT JOIN main_departments md ON sd.main_department_id = md.id
            LEFT JOIN shifts sh ON (sl.shift_id = sh.id OR (sl.shift_id IS NULL AND sl.shift_type = CASE sh.shift_code WHEN 'A' THEN 'first' WHEN 'B' THEN 'second' WHEN 'C' THEN 'third' END))
            JOIN users u ON sl.supervisor_id = u.id
            LEFT JOIN users u_ack ON sl.acknowledge_to_supervisor_id = u_ack.id
            LEFT JOIN users u_by ON sl.acknowledged_by_supervisor_id = u_by.id
            {where_clause}
            ORDER BY sl.shift_date DESC, 
                     CASE sl.shift_type 
                         WHEN 'third' THEN 3 
                         WHEN 'second' THEN 2 
                         WHEN 'first' THEN 1 
                         ELSE 0 
                     END DESC,
                     sl.id DESC
            LIMIT ? OFFSET ?;
        """
        params.extend([limit, offset])
        return conn.execute(query, params).fetchall()

    @staticmethod
    def count_logs(
        conn: Any,
        department_id: Optional[int] = None,
        sub_department_id: Optional[int] = None,
        shift_date: Optional[str] = None,
        before_date: Optional[str] = None,
        shift_type: Optional[str] = None,
        target_outcome: Optional[str] = None,
        supervisor_id: Optional[int] = None,
    ) -> int:
        conditions = []
        params = []

        if sub_department_id:
            conditions.append("(sl.sub_department_id = ? OR sl.department_id = ?)")
            params.extend([sub_department_id, sub_department_id])
        elif department_id:
            conditions.append("(sl.department_id = ? OR sl.sub_department_id IN (SELECT id FROM sub_departments WHERE main_department_id = ?))")
            params.extend([department_id, department_id])

        if shift_date:
            conditions.append("sl.shift_date = ?")
            params.append(shift_date)
        if before_date:
            conditions.append("sl.shift_date < ?")
            params.append(before_date)
        if shift_type:
            conditions.append("sl.shift_type = ?")
            params.append(shift_type)
        if target_outcome:
            conditions.append("sl.target_outcome = ?")
            params.append(target_outcome)
        if supervisor_id:
            conditions.append("sl.supervisor_id = ?")
            params.append(supervisor_id)

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        query = f"SELECT COUNT(*) as cnt FROM shift_logs sl {where_clause};"
        row = conn.execute(query, params).fetchone()
        return row["cnt"] if row else 0

    @staticmethod
    def update(
        conn: Any,
        log_id: int,
        task_description: str,
        target_description: str,
        briefing_summary: str,
        target_outcome: str,
        reason_not_achieved: Optional[str],
        responsible_person: Optional[str],
        next_shift_instructions: Optional[str],
        handover_status: str,
        timestamp: str,
        acknowledge_to_supervisor_id: Optional[int] = None,
    ) -> None:
        query = """
            UPDATE shift_logs
            SET task_description = ?,
                target_description = ?,
                briefing_summary = ?,
                target_outcome = ?,
                reason_not_achieved = ?,
                responsible_person = ?,
                next_shift_instructions = ?,
                handover_status = ?,
                acknowledge_to_supervisor_id = ?,
                updated_at = ?
            WHERE id = ?;
        """
        conn.execute(query, (
            task_description.strip(),
            target_description.strip(),
            briefing_summary.strip(),
            target_outcome,
            reason_not_achieved.strip() if reason_not_achieved else None,
            responsible_person.strip() if responsible_person else None,
            next_shift_instructions.strip() if next_shift_instructions else None,
            handover_status,
            acknowledge_to_supervisor_id,
            timestamp,
            log_id,
        ))

    @staticmethod
    def get_pending_handovers_for_dept(
        conn: Any,
        department_id: int
    ) -> List[Any]:
        """Finds unacknowledged shift logs in this department/sub-department."""
        query = """
            SELECT sl.id, sl.log_id, sl.department_id, sl.sub_department_id, sl.shift_date, sl.shift_type,
                   sl.supervisor_id, sl.task_description, sl.target_description,
                   sl.reason_not_achieved, sl.responsible_person, sl.next_shift_instructions,
                   sl.created_at,
                   d.name as department_name, d.code as department_code,
                   sd.name as sub_department_name,
                   u.full_name as supervisor_name
            FROM shift_logs sl
            LEFT JOIN departments d ON sl.department_id = d.id
            LEFT JOIN sub_departments sd ON sl.sub_department_id = sd.id
            JOIN users u ON sl.supervisor_id = u.id
            WHERE (sl.department_id = ? OR sl.sub_department_id = ? OR sl.sub_department_id IN (SELECT id FROM sub_departments WHERE main_department_id = ?))
              AND sl.handover_status != 'acknowledged'
            ORDER BY sl.shift_date DESC, sl.id DESC;
        """
        return conn.execute(query, (department_id, department_id, department_id)).fetchall()

    @staticmethod
    def get_pending_notifications_for_supervisor(
        conn: Any,
        supervisor_id: int,
    ) -> List[Any]:
        """Finds unacknowledged shift logs explicitly assigned to the given supervisor."""
        query = """
            SELECT sl.id, sl.log_id, sl.shift_date, sl.shift_type, sl.briefing_summary,
                   sl.target_outcome, sl.created_at,
                   d.name as department_name,
                   sd.name as sub_department_name,
                   u.full_name as supervisor_name
            FROM shift_logs sl
            LEFT JOIN departments d ON sl.department_id = d.id
            LEFT JOIN sub_departments sd ON sl.sub_department_id = sd.id
            JOIN users u ON sl.supervisor_id = u.id
            WHERE sl.acknowledge_to_supervisor_id = ?
              AND sl.handover_status != 'acknowledged'
            ORDER BY sl.id DESC
            LIMIT 20;
        """
        return conn.execute(query, (supervisor_id,)).fetchall()

    @staticmethod
    def mark_as_acknowledged(
        conn: Any,
        source_shift_log_id: int,
        supervisor_id: int,
        notes: Optional[str],
        timestamp: str,
        acknowledging_shift_log_id: Optional[int] = None,
    ) -> None:
        """Marks a shift log as acknowledged and stores the acknowledging supervisor's ID."""
        ack_log_id = acknowledging_shift_log_id or source_shift_log_id
        conn.execute(
            """
            INSERT OR REPLACE INTO handover_acknowledgements (
                source_shift_log_id, acknowledging_shift_log_id,
                acknowledged_by_supervisor_id, acknowledged_at, acknowledgement_notes
            )
            VALUES (?, ?, ?, ?, ?);
            """,
            (
                source_shift_log_id,
                ack_log_id,
                supervisor_id,
                timestamp,
                notes.strip() if notes else "Marked as Acknowledged",
            ),
        )

        conn.execute(
            """
            UPDATE shift_logs
            SET handover_status = 'acknowledged',
                acknowledged_by_supervisor_id = ?,
                acknowledged_at = ?,
                updated_at = ?
            WHERE id = ?;
            """,
            (supervisor_id, timestamp, timestamp, source_shift_log_id),
        )

    @staticmethod
    def acknowledge_handover(
        conn: Any,
        source_shift_log_id: int,
        acknowledging_shift_log_id: int,
        supervisor_id: int,
        notes: Optional[str],
        timestamp: str,
    ) -> int:
        ShiftLogRepository.mark_as_acknowledged(
            conn=conn,
            source_shift_log_id=source_shift_log_id,
            supervisor_id=supervisor_id,
            notes=notes,
            timestamp=timestamp,
            acknowledging_shift_log_id=acknowledging_shift_log_id,
        )
        return source_shift_log_id

    @staticmethod
    def get_acknowledgements_for_log(
        conn: Any,
        log_id: int
    ) -> List[Any]:
        query = """
            SELECT ha.id, ha.source_shift_log_id, ha.acknowledging_shift_log_id,
                   ha.acknowledged_by_supervisor_id, ha.acknowledged_at, ha.acknowledgement_notes,
                   u.full_name as supervisor_name
            FROM handover_acknowledgements ha
            JOIN users u ON ha.acknowledged_by_supervisor_id = u.id
            WHERE ha.source_shift_log_id = ?
            ORDER BY ha.acknowledged_at DESC;
        """
        return conn.execute(query, (log_id,)).fetchall()

    @staticmethod
    def get_comments_for_log(
        conn: Any,
        log_id: int
    ) -> List[Any]:
        query = """
            SELECT ac.id, ac.admin_id, ac.comment_text, ac.created_at,
                   u.username as admin_username, u.full_name as admin_name
            FROM admin_comments ac
            JOIN users u ON ac.admin_id = u.id
            WHERE ac.shift_log_id = ?
            ORDER BY ac.created_at ASC;
        """
        return conn.execute(query, (log_id,)).fetchall()


class CommentRepository:
    """Persists administrative supervisory notes on shift logs."""
    @staticmethod
    def create(
        conn: Any,
        shift_log_id: int,
        admin_id: int,
        comment_text: str,
        timestamp: str
    ) -> int:
        query = """
            INSERT INTO admin_comments (shift_log_id, admin_id, comment_text, created_at)
            VALUES (?, ?, ?, ?);
        """
        cursor = conn.execute(query, (shift_log_id, admin_id, comment_text.strip(), timestamp))
        return cursor.lastrowid

    @staticmethod
    def list_by_log(
        conn: Any,
        shift_log_id: int
    ) -> List[Any]:
        return ShiftLogRepository.get_comments_for_log(conn, shift_log_id)
