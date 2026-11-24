"""Migration 003: Main Departments, Sub-Departments, Shifts, and KPI Transformation

Idempotent migration script for MariaDB 13.0.2 and SQLite fallback.
Applies cleanly to existing production databases without data loss.
"""
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

# Ensure project root is on sys.path
BASE_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE_DIR))

from backend.app.database.connection import get_db_connection, _is_sqlite_target
from backend.app.config import settings


INITIAL_SHIFTS = [
    ("First Shift", "A", "06:00", "14:00"),
    ("Second Shift", "B", "14:00", "22:00"),
    ("Third Shift", "C", "22:00", "06:00"),
]

DEFAULT_MAIN_DEPARTMENTS = [
    ("Assembly Line 1", "Primary automotive assembly line", [("Main Assembly", "General assembly operations"), ("Sub-Assembly", "Sub-assembly components")]),
    ("Machining & Fabrication", "CNC machining and parts fabrication", [("CNC Milling", "CNC milling cells"), ("Turning", "Lathe & turning cells")]),
    ("Packaging & Logistics", "Final packaging and shipping warehouse", [("Inbound", "Receiving and material intake"), ("Outbound", "Shipping and distribution"), ("Packaging", "Product packaging and boxing")]),
    ("Quality Assurance", "Quality inspection and testing laboratory", [("Incoming Quality", "Incoming raw material testing"), ("Final Audit", "End of line inspection")]),
    ("Plant Maintenance", "Facility equipment maintenance and repair", [("Mechanical", "Mechanical maintenance"), ("Electrical", "Electrical & automation systems")]),
]


def apply_migration(db_target: Optional[str] = None):
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    target_name = db_target or settings.DB_NAME
    print(f"[MIGRATION 003] Applying to target: {target_name}")

    with get_db_connection(db_target) as conn:
        is_sqlite = _is_sqlite_target(db_target)

        # 1. Create main_departments table
        if is_sqlite:
            conn.execute("""
            CREATE TABLE IF NOT EXISTS main_departments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT,
                is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """)
        else:
            conn.execute("""
            CREATE TABLE IF NOT EXISTS main_departments (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(150) NOT NULL UNIQUE,
                description TEXT NULL,
                is_active TINYINT(1) NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
                created_at VARCHAR(64) NOT NULL,
                updated_at VARCHAR(64) NOT NULL,
                INDEX idx_main_dept_active (is_active)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
            """)

        # 2. Create sub_departments table
        if is_sqlite:
            conn.execute("""
            CREATE TABLE IF NOT EXISTS sub_departments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                main_department_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (main_department_id) REFERENCES main_departments(id) ON DELETE RESTRICT,
                UNIQUE (main_department_id, name)
            );
            """)
        else:
            conn.execute("""
            CREATE TABLE IF NOT EXISTS sub_departments (
                id INT AUTO_INCREMENT PRIMARY KEY,
                main_department_id INT NOT NULL,
                name VARCHAR(150) NOT NULL,
                description TEXT NULL,
                is_active TINYINT(1) NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
                created_at VARCHAR(64) NOT NULL,
                updated_at VARCHAR(64) NOT NULL,
                FOREIGN KEY (main_department_id) REFERENCES main_departments(id) ON DELETE RESTRICT,
                UNIQUE KEY uq_main_sub_name (main_department_id, name),
                INDEX idx_sub_dept_main (main_department_id),
                INDEX idx_sub_dept_active (is_active)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
            """)

        # 3. Create shifts table
        if is_sqlite:
            conn.execute("""
            CREATE TABLE IF NOT EXISTS shifts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                shift_name TEXT NOT NULL,
                shift_code TEXT NOT NULL UNIQUE,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """)
        else:
            conn.execute("""
            CREATE TABLE IF NOT EXISTS shifts (
                id INT AUTO_INCREMENT PRIMARY KEY,
                shift_name VARCHAR(100) NOT NULL,
                shift_code VARCHAR(10) NOT NULL UNIQUE,
                start_time VARCHAR(20) NOT NULL,
                end_time VARCHAR(20) NOT NULL,
                is_active TINYINT(1) NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
                created_at VARCHAR(64) NOT NULL,
                updated_at VARCHAR(64) NOT NULL,
                INDEX idx_shifts_active (is_active)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
            """)

        # Seed initial shifts
        for sname, scode, start_t, end_t in INITIAL_SHIFTS:
            if is_sqlite:
                conn.execute("""
                INSERT OR IGNORE INTO shifts (shift_name, shift_code, start_time, end_time, is_active, created_at, updated_at)
                VALUES (?, ?, ?, ?, 1, ?, ?);
                """, (sname, scode, start_t, end_t, now_utc, now_utc))
            else:
                conn.execute("""
                INSERT IGNORE INTO shifts (shift_name, shift_code, start_time, end_time, is_active, created_at, updated_at)
                VALUES (%s, %s, %s, %s, 1, %s, %s);
                """, (sname, scode, start_t, end_t, now_utc, now_utc))

        # 4. Migrate existing departments into main_departments
        dept_cur = conn.execute("SELECT id, name, description, is_active, created_at FROM departments")
        existing_depts = dept_cur.fetchall()
        for d in existing_depts:
            dept_id = d["id"]
            dept_name = d["name"]
            dept_desc = d.get("description")
            is_active = d.get("is_active", 1)
            c_at = d.get("created_at", now_utc)

            # Insert into main_departments
            if is_sqlite:
                conn.execute("""
                INSERT OR IGNORE INTO main_departments (id, name, description, is_active, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?);
                """, (dept_id, dept_name, dept_desc, is_active, c_at, now_utc))
            else:
                conn.execute("""
                INSERT IGNORE INTO main_departments (id, name, description, is_active, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s);
                """, (dept_id, dept_name, dept_desc, is_active, c_at, now_utc))

            # Ensure default sub-department exists for this main department
            sub_name = f"{dept_name} - General"
            if is_sqlite:
                conn.execute("""
                INSERT OR IGNORE INTO sub_departments (id, main_department_id, name, description, is_active, created_at, updated_at)
                VALUES (?, ?, ?, ?, 1, ?, ?);
                """, (dept_id, dept_id, sub_name, "Default operational area", now_utc, now_utc))
            else:
                conn.execute("""
                INSERT IGNORE INTO sub_departments (id, main_department_id, name, description, is_active, created_at, updated_at)
                VALUES (%s, %s, %s, %s, 1, %s, %s);
                """, (dept_id, dept_id, sub_name, "Default operational area", now_utc, now_utc))

        # Also seed any extra default main departments and sub-departments
        for mname, mdesc, sub_list in DEFAULT_MAIN_DEPARTMENTS:
            if is_sqlite:
                conn.execute("""
                INSERT OR IGNORE INTO main_departments (name, description, is_active, created_at, updated_at)
                VALUES (?, ?, 1, ?, ?);
                """, (mname, mdesc, now_utc, now_utc))
            else:
                conn.execute("""
                INSERT IGNORE INTO main_departments (name, description, is_active, created_at, updated_at)
                VALUES (%s, %s, 1, %s, %s);
                """, (mname, mdesc, now_utc, now_utc))

            # Fetch main dept id
            m_cur = conn.execute("SELECT id FROM main_departments WHERE name = ?", (mname,))
            m_row = m_cur.fetchone()
            if m_row:
                mid = m_row["id"]
                for sname, sdesc in sub_list:
                    if is_sqlite:
                        conn.execute("""
                        INSERT OR IGNORE INTO sub_departments (main_department_id, name, description, is_active, created_at, updated_at)
                        VALUES (?, ?, ?, 1, ?, ?);
                        """, (mid, sname, sdesc, now_utc, now_utc))
                    else:
                        conn.execute("""
                        INSERT IGNORE INTO sub_departments (main_department_id, name, description, is_active, created_at, updated_at)
                        VALUES (%s, %s, %s, 1, %s, %s);
                        """, (mid, sname, sdesc, now_utc, now_utc))

        # 5. Add columns to users if missing
        if is_sqlite:
            try:
                conn.execute("ALTER TABLE users ADD COLUMN main_department_id INTEGER;")
            except Exception:
                pass
        else:
            try:
                conn.execute("ALTER TABLE users ADD COLUMN main_department_id INT NULL;")
            except Exception:
                pass

        # Populate users.main_department_id from department_id
        conn.execute("UPDATE users SET main_department_id = department_id WHERE main_department_id IS NULL AND department_id IS NOT NULL")

        # 6. Add columns to shift_logs if missing
        if is_sqlite:
            try:
                conn.execute("ALTER TABLE shift_logs ADD COLUMN sub_department_id INTEGER;")
            except Exception:
                pass
            try:
                conn.execute("ALTER TABLE shift_logs ADD COLUMN shift_id INTEGER;")
            except Exception:
                pass
        else:
            try:
                conn.execute("ALTER TABLE shift_logs ADD COLUMN sub_department_id INT NULL;")
            except Exception:
                pass
            try:
                conn.execute("ALTER TABLE shift_logs ADD COLUMN shift_id INT NULL;")
            except Exception:
                pass

        # Populate shift_logs.sub_department_id from department_id
        conn.execute("UPDATE shift_logs SET sub_department_id = department_id WHERE sub_department_id IS NULL AND department_id IS NOT NULL")

        # Map shift_type ('first', 'second', 'third') to shift_id (1, 2, 3)
        conn.execute("UPDATE shift_logs SET shift_id = 1 WHERE shift_id IS NULL AND shift_type = 'first'")
        conn.execute("UPDATE shift_logs SET shift_id = 2 WHERE shift_id IS NULL AND shift_type = 'second'")
        conn.execute("UPDATE shift_logs SET shift_id = 3 WHERE shift_id IS NULL AND shift_type = 'third'")

        # Drop legacy unique index on (department_id, shift_date, shift_type) to support multiple sub-departments
        if not is_sqlite:
            try:
                conn.execute("ALTER TABLE shift_logs DROP INDEX uq_dept_date_shift;")
            except Exception:
                pass
            try:
                conn.execute("ALTER TABLE shift_logs ADD UNIQUE KEY uq_subdept_date_shift (sub_department_id, shift_date, shift_type);")
            except Exception:
                pass

        # 7. Add KPI columns to shift_log_tasks
        kpi_cols = [
            ("kpi_name", "TEXT" if is_sqlite else "VARCHAR(255) NULL"),
            ("target_value", "REAL" if is_sqlite else "DECIMAL(12,2) NULL"),
            ("actual_value", "REAL" if is_sqlite else "DECIMAL(12,2) NULL"),
            ("measurement_direction", "TEXT NOT NULL DEFAULT 'higher_is_better'" if is_sqlite else "VARCHAR(20) NOT NULL DEFAULT 'higher_is_better'"),
            ("corrective_action", "TEXT NULL"),
            ("target_completion_date", "TEXT NULL" if is_sqlite else "VARCHAR(20) NULL"),
        ]
        for col_name, col_def in kpi_cols:
            try:
                conn.execute(f"ALTER TABLE shift_log_tasks ADD COLUMN {col_name} {col_def};")
            except Exception:
                pass

        # Populate kpi_name from task_description if null
        conn.execute("UPDATE shift_log_tasks SET kpi_name = task_description WHERE kpi_name IS NULL AND task_description IS NOT NULL")

        # 8. Record in schema_migrations
        if is_sqlite:
            conn.execute("""
            INSERT OR IGNORE INTO schema_migrations (version, name, applied_at)
            VALUES (3, '003_main_sub_departments_and_kpis', ?);
            """, (now_utc,))
        else:
            conn.execute("""
            INSERT IGNORE INTO schema_migrations (version, name, applied_at)
            VALUES (3, '003_main_sub_departments_and_kpis', %s);
            """, (now_utc,))

        conn.commit()
    print("[MIGRATION 003] Successfully applied.")


if __name__ == "__main__":
    apply_migration()
