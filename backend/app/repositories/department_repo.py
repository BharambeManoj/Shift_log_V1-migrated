"""Department & Shift Repository

Queries departments, main_departments, sub_departments, and shifts tables with parameterized SQL.
"""
from typing import List, Optional, Any


class DepartmentRepository:
    # -------------------------------------------------------------------------
    # Legacy Departments
    # -------------------------------------------------------------------------
    @staticmethod
    def list_active(conn: Any) -> List[Any]:
        query = """
            SELECT id, name, code, is_active, created_at
            FROM departments
            WHERE is_active = 1
            ORDER BY name ASC;
        """
        return conn.execute(query).fetchall()

    @staticmethod
    def get_by_id(conn: Any, dept_id: int) -> Optional[Any]:
        query = "SELECT id, name, code, is_active, created_at FROM departments WHERE id = ?;"
        return conn.execute(query, (dept_id,)).fetchone()

    # -------------------------------------------------------------------------
    # Main Departments
    # -------------------------------------------------------------------------
    @staticmethod
    def list_main_departments(conn: Any, active_only: bool = False) -> List[Any]:
        query = """
            SELECT m.id, m.name, m.description, m.is_active, m.created_at, m.updated_at,
                   COUNT(s.id) as sub_departments_count
            FROM main_departments m
            LEFT JOIN sub_departments s ON m.id = s.main_department_id
        """
        if active_only:
            query += " WHERE m.is_active = 1"
        query += " GROUP BY m.id ORDER BY m.name ASC;"
        return conn.execute(query).fetchall()

    @staticmethod
    def get_main_department_by_id(conn: Any, main_dept_id: int) -> Optional[Any]:
        query = """
            SELECT id, name, description, is_active, created_at, updated_at
            FROM main_departments
            WHERE id = ?;
        """
        return conn.execute(query, (main_dept_id,)).fetchone()

    @staticmethod
    def get_main_department_by_name(conn: Any, name: str) -> Optional[Any]:
        query = "SELECT id, name, description, is_active FROM main_departments WHERE LOWER(name) = LOWER(?);"
        return conn.execute(query, (name.strip(),)).fetchone()

    @staticmethod
    def create_main_department(conn: Any, name: str, description: Optional[str], timestamp: str) -> int:
        query = """
            INSERT INTO main_departments (name, description, is_active, created_at, updated_at)
            VALUES (?, ?, 1, ?, ?);
        """
        cur = conn.execute(query, (name.strip(), description, timestamp, timestamp))
        return cur.lastrowid

    @staticmethod
    def update_main_department(conn: Any, main_dept_id: int, name: str, description: Optional[str], timestamp: str) -> None:
        query = """
            UPDATE main_departments
            SET name = ?, description = ?, updated_at = ?
            WHERE id = ?;
        """
        conn.execute(query, (name.strip(), description, timestamp, main_dept_id))

    @staticmethod
    def set_main_department_status(conn: Any, main_dept_id: int, is_active: int, timestamp: str) -> None:
        query = "UPDATE main_departments SET is_active = ?, updated_at = ? WHERE id = ?;"
        conn.execute(query, (is_active, timestamp, main_dept_id))

    @staticmethod
    def count_shift_logs_by_main_department(conn: Any, main_dept_id: int) -> int:
        query = """
            SELECT COUNT(sl.id) as count
            FROM shift_logs sl
            JOIN sub_departments s ON sl.sub_department_id = s.id
            WHERE s.main_department_id = ?;
        """
        row = conn.execute(query, (main_dept_id,)).fetchone()
        if row:
            return row["count"] if isinstance(row, dict) else row[0]
        return 0

    @staticmethod
    def delete_main_department(conn: Any, main_dept_id: int) -> None:
        conn.execute("DELETE FROM sub_departments WHERE main_department_id = ?;", (main_dept_id,))
        conn.execute("DELETE FROM main_departments WHERE id = ?;", (main_dept_id,))

    # -------------------------------------------------------------------------
    # Sub-Departments
    # -------------------------------------------------------------------------
    @staticmethod
    def list_sub_departments(conn: Any, main_department_id: Optional[int] = None, active_only: bool = False) -> List[Any]:
        params = []
        conditions = []
        if main_department_id:
            conditions.append("s.main_department_id = ?")
            params.append(main_department_id)
        if active_only:
            conditions.append("s.is_active = 1")

        where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""
        query = f"""
            SELECT s.id, s.main_department_id, s.name, s.description, s.is_active, s.created_at, s.updated_at,
                   m.name as main_department_name
            FROM sub_departments s
            JOIN main_departments m ON s.main_department_id = m.id
            {where_clause}
            ORDER BY m.name ASC, s.name ASC;
        """
        return conn.execute(query, tuple(params)).fetchall()

    @staticmethod
    def get_sub_department_by_id(conn: Any, sub_dept_id: int) -> Optional[Any]:
        query = """
            SELECT s.id, s.main_department_id, s.name, s.description, s.is_active, s.created_at, s.updated_at,
                   m.name as main_department_name
            FROM sub_departments s
            JOIN main_departments m ON s.main_department_id = m.id
            WHERE s.id = ?;
        """
        return conn.execute(query, (sub_dept_id,)).fetchone()

    @staticmethod
    def get_sub_department_by_name(conn: Any, main_department_id: int, name: str) -> Optional[Any]:
        query = """
            SELECT id, main_department_id, name, description, is_active
            FROM sub_departments
            WHERE main_department_id = ? AND LOWER(name) = LOWER(?);
        """
        return conn.execute(query, (main_department_id, name.strip())).fetchone()

    @staticmethod
    def create_sub_department(conn: Any, main_department_id: int, name: str, description: Optional[str], timestamp: str) -> int:
        query = """
            INSERT INTO sub_departments (main_department_id, name, description, is_active, created_at, updated_at)
            VALUES (?, ?, ?, 1, ?, ?);
        """
        cur = conn.execute(query, (main_department_id, name.strip(), description, timestamp, timestamp))
        return cur.lastrowid

    @staticmethod
    def update_sub_department(conn: Any, sub_dept_id: int, name: str, description: Optional[str], timestamp: str) -> None:
        query = """
            UPDATE sub_departments
            SET name = ?, description = ?, updated_at = ?
            WHERE id = ?;
        """
        conn.execute(query, (name.strip(), description, timestamp, sub_dept_id))

    @staticmethod
    def set_sub_department_status(conn: Any, sub_dept_id: int, is_active: int, timestamp: str) -> None:
        query = "UPDATE sub_departments SET is_active = ?, updated_at = ? WHERE id = ?;"
        conn.execute(query, (is_active, timestamp, sub_dept_id))

    @staticmethod
    def count_shift_logs_by_sub_department(conn: Any, sub_dept_id: int) -> int:
        query = "SELECT COUNT(*) as count FROM shift_logs WHERE sub_department_id = ?;"
        row = conn.execute(query, (sub_dept_id,)).fetchone()
        if row:
            return row["count"] if isinstance(row, dict) else row[0]
        return 0

    @staticmethod
    def delete_sub_department(conn: Any, sub_dept_id: int) -> None:
        conn.execute("DELETE FROM sub_departments WHERE id = ?;", (sub_dept_id,))

    # -------------------------------------------------------------------------
    # Database-Driven Shifts
    # -------------------------------------------------------------------------
    @staticmethod
    def list_shifts(conn: Any, active_only: bool = False) -> List[Any]:
        query = """
            SELECT s.id, s.shift_name, s.shift_code, s.start_time, s.end_time, s.is_active, s.created_at, s.updated_at,
                   COALESCE((
                       SELECT COUNT(*)
                       FROM shift_logs sl
                       WHERE sl.shift_id = s.id 
                          OR (sl.shift_id IS NULL AND sl.shift_type = CASE s.shift_code WHEN 'A' THEN 'first' WHEN 'B' THEN 'second' WHEN 'C' THEN 'third' ELSE '' END)
                   ), 0) as historical_logs_count
            FROM shifts s
        """
        if active_only:
            query += " WHERE s.is_active = 1"
        query += " ORDER BY s.id ASC;"
        return conn.execute(query).fetchall()

    @staticmethod
    def get_shift_by_id(conn: Any, shift_id: int) -> Optional[Any]:
        query = "SELECT id, shift_name, shift_code, start_time, end_time, is_active, created_at, updated_at FROM shifts WHERE id = ?;"
        return conn.execute(query, (shift_id,)).fetchone()

    @staticmethod
    def get_shift_by_code(conn: Any, shift_code: str) -> Optional[Any]:
        query = "SELECT id, shift_name, shift_code, start_time, end_time, is_active FROM shifts WHERE LOWER(shift_code) = LOWER(?);"
        return conn.execute(query, (shift_code.strip(),)).fetchone()

    @staticmethod
    def count_shift_logs_by_shift(conn: Any, shift_id: int) -> int:
        shift = DepartmentRepository.get_shift_by_id(conn, shift_id)
        if not shift:
            return 0
        code = (shift["shift_code"] if isinstance(shift, dict) else shift[2]).upper()
        type_map = {"A": "first", "B": "second", "C": "third"}
        shift_type = type_map.get(code)
        if shift_type:
            query = """
                SELECT COUNT(*) as count 
                FROM shift_logs 
                WHERE shift_id = ? 
                   OR (shift_id IS NULL AND shift_type = ?);
            """
            row = conn.execute(query, (shift_id, shift_type)).fetchone()
        else:
            query = "SELECT COUNT(*) as count FROM shift_logs WHERE shift_id = ?;"
            row = conn.execute(query, (shift_id,)).fetchone()
        if row:
            return row["count"] if isinstance(row, dict) else row[0]
        return 0

    @staticmethod
    def delete_shift(conn: Any, shift_id: int) -> None:
        conn.execute("DELETE FROM shifts WHERE id = ?;", (shift_id,))

    @staticmethod
    def create_shift(conn: Any, shift_name: str, shift_code: str, start_time: str, end_time: str, timestamp: str) -> int:
        query = """
            INSERT INTO shifts (shift_name, shift_code, start_time, end_time, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, 1, ?, ?);
        """
        cur = conn.execute(query, (shift_name.strip(), shift_code.strip().upper(), start_time.strip(), end_time.strip(), timestamp, timestamp))
        return cur.lastrowid

    @staticmethod
    def update_shift(conn: Any, shift_id: int, shift_name: str, shift_code: str, start_time: str, end_time: str, timestamp: str) -> None:
        query = """
            UPDATE shifts
            SET shift_name = ?, shift_code = ?, start_time = ?, end_time = ?, updated_at = ?
            WHERE id = ?;
        """
        conn.execute(query, (shift_name.strip(), shift_code.strip().upper(), start_time.strip(), end_time.strip(), timestamp, shift_id))

    @staticmethod
    def set_shift_status(conn: Any, shift_id: int, is_active: int, timestamp: str) -> None:
        query = "UPDATE shifts SET is_active = ?, updated_at = ? WHERE id = ?;"
        conn.execute(query, (is_active, timestamp, shift_id))
