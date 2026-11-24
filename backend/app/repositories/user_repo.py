"""User Repository

Handles data access queries for the users table with parameterized SQL.
"""
from typing import Dict, List, Optional, Any


class UserRepository:
    @staticmethod
    def get_by_username(conn: Any, username: str) -> Optional[Any]:
        query = """
            SELECT u.id, u.username, u.password_hash, u.full_name, u.role, 
                   u.department_id, u.main_department_id, u.is_active, u.created_at, u.updated_at,
                   d.name as department_name, d.code as department_code,
                   md.name as main_department_name
            FROM users u
            LEFT JOIN departments d ON u.department_id = d.id
            LEFT JOIN main_departments md ON u.main_department_id = md.id
            WHERE LOWER(u.username) = LOWER(?);
        """
        return conn.execute(query, (username.strip(),)).fetchone()

    @staticmethod
    def get_by_id(conn: Any, user_id: int) -> Optional[Any]:
        query = """
            SELECT u.id, u.username, u.password_hash, u.full_name, u.role, 
                   u.department_id, u.main_department_id, u.is_active, u.created_at, u.updated_at,
                   d.name as department_name, d.code as department_code,
                   md.name as main_department_name
            FROM users u
            LEFT JOIN departments d ON u.department_id = d.id
            LEFT JOIN main_departments md ON u.main_department_id = md.id
            WHERE u.id = ?;
        """
        return conn.execute(query, (user_id,)).fetchone()

    @staticmethod
    def create(
        conn: Any,
        username: str,
        password_hash: str,
        full_name: str,
        role: str,
        department_id: Optional[int],
        timestamp: str,
        main_department_id: Optional[int] = None,
    ) -> int:
        main_dept = main_department_id or department_id
        legacy_dept = department_id
        query = """
            INSERT INTO users (username, password_hash, full_name, role, department_id, main_department_id, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?);
        """
        cursor = conn.execute(query, (
            username.strip().lower(),
            password_hash,
            full_name.strip(),
            role,
            legacy_dept,
            main_dept,
            timestamp,
            timestamp
        ))
        return cursor.lastrowid

    @staticmethod
    def list_all(
        conn: Any,
        role: Optional[str] = None
    ) -> List[Any]:
        if role:
            query = """
                SELECT u.id, u.username, u.full_name, u.role, u.department_id, u.main_department_id, u.is_active, 
                       u.created_at, u.updated_at, d.name as department_name, d.code as department_code,
                       md.name as main_department_name
                FROM users u
                LEFT JOIN departments d ON u.department_id = d.id
                LEFT JOIN main_departments md ON u.main_department_id = md.id
                WHERE u.role = ?
                ORDER BY u.created_at DESC;
            """
            return conn.execute(query, (role,)).fetchall()
        else:
            query = """
                SELECT u.id, u.username, u.full_name, u.role, u.department_id, u.main_department_id, u.is_active, 
                       u.created_at, u.updated_at, d.name as department_name, d.code as department_code,
                       md.name as main_department_name
                FROM users u
                LEFT JOIN departments d ON u.department_id = d.id
                LEFT JOIN main_departments md ON u.main_department_id = md.id
                ORDER BY u.created_at DESC;
            """
            return conn.execute(query).fetchall()

    @staticmethod
    def set_active_status(
        conn: Any,
        user_id: int,
        is_active: int,
        timestamp: str
    ) -> None:
        query = """
            UPDATE users
            SET is_active = ?, updated_at = ?
            WHERE id = ?;
        """
        conn.execute(query, (is_active, timestamp, user_id))

    @staticmethod
    def update_profile(
        conn: Any,
        user_id: int,
        full_name: str,
        department_id: Optional[int],
        timestamp: str,
        main_department_id: Optional[int] = None,
    ) -> None:
        main_dept = main_department_id or department_id
        legacy_dept = department_id
        query = """
            UPDATE users
            SET full_name = ?, department_id = ?, main_department_id = ?, updated_at = ?
            WHERE id = ?;
        """
        conn.execute(query, (full_name.strip(), legacy_dept, main_dept, timestamp, user_id))

    @staticmethod
    def update_password(
        conn: Any,
        user_id: int,
        password_hash: str,
        timestamp: str
    ) -> None:
        query = """
            UPDATE users
            SET password_hash = ?, updated_at = ?
            WHERE id = ?;
        """
        conn.execute(query, (password_hash, timestamp, user_id))

    @staticmethod
    def count_active_admins(conn: Any) -> int:
        query = "SELECT COUNT(*) as count FROM users WHERE role = 'admin' AND is_active = 1;"
        row = conn.execute(query).fetchone()
        if row:
            return row["count"] if isinstance(row, dict) else row[0]
        return 0

    @staticmethod
    def delete_sessions_for_user(conn: Any, user_id: int) -> None:
        conn.execute("DELETE FROM sessions WHERE user_id = ?;", (user_id,))

    @staticmethod
    def count_shift_logs_by_user(conn: Any, user_id: int) -> int:
        query = """
            SELECT COUNT(*) as count 
            FROM shift_logs 
            WHERE supervisor_id = ? 
               OR acknowledge_to_supervisor_id = ? 
               OR acknowledged_by_supervisor_id = ?;
        """
        row = conn.execute(query, (user_id, user_id, user_id)).fetchone()
        if row:
            return row["count"] if isinstance(row, dict) else row[0]
        return 0

    @staticmethod
    def delete_user(conn: Any, user_id: int) -> None:
        conn.execute("DELETE FROM sessions WHERE user_id = ?;", (user_id,))
        conn.execute("DELETE FROM users WHERE id = ?;", (user_id,))

    @staticmethod
    def get_supervisors_by_department(
        conn: Any,
        department_id: int
    ) -> List[Any]:
        query = """
            SELECT u.id, u.username, u.full_name, u.role, u.department_id, u.main_department_id, u.is_active, 
                   u.created_at, u.updated_at, d.name as department_name, d.code as department_code,
                   md.name as main_department_name
            FROM users u
            LEFT JOIN departments d ON u.department_id = d.id
            LEFT JOIN main_departments md ON u.main_department_id = md.id
            WHERE u.role = 'supervisor' 
              AND (u.main_department_id = ? OR u.department_id = ?)
              AND u.is_active = 1
            ORDER BY u.full_name ASC;
        """
        return conn.execute(query, (department_id, department_id)).fetchall()
