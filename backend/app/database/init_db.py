"""Database Initialization for MariaDB 13.0.2 & Legacy SQLite Fallback

Ensures all 9 tables, indexes, triggers, and default manufacturing departments exist.
"""
import os
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from .connection import get_db_connection, _is_sqlite_target
from ..config import BASE_DIR, settings

DEFAULT_DEPARTMENTS = [
    ("Assembly Line 1", "ASSY_1", "Primary automotive assembly line"),
    ("Machining & Fabrication", "MACH", "CNC machining and parts fabrication"),
    ("Packaging & Logistics", "PKG", "Final packaging and shipping warehouse"),
    ("Quality Assurance", "QA", "Quality inspection and testing laboratory"),
    ("Plant Maintenance", "MAINT", "Facility equipment maintenance and repair"),
]

DEFAULT_MAIN_DEPARTMENTS = [
    ("Assembly Line 1", "Primary automotive assembly line", [("Main Assembly", "General assembly operations"), ("Sub-Assembly", "Sub-assembly components")]),
    ("Machining & Fabrication", "CNC machining and parts fabrication", [("CNC Milling", "CNC milling cells"), ("Turning", "Lathe & turning cells")]),
    ("Packaging & Logistics", "Final packaging and shipping warehouse", [("Inbound", "Receiving and material intake"), ("Outbound", "Shipping and distribution"), ("Packaging", "Product packaging and boxing")]),
    ("Quality Assurance", "Quality inspection and testing laboratory", [("Incoming Quality", "Incoming raw material testing"), ("Final Audit", "End of line inspection")]),
    ("Plant Maintenance", "Facility equipment maintenance and repair", [("Mechanical", "Mechanical maintenance"), ("Electrical", "Electrical & automation systems")]),
]

DEFAULT_SHIFTS = [
    ("First Shift", "A", "06:00", "14:00"),
    ("Second Shift", "B", "14:00", "22:00"),
    ("Third Shift", "C", "22:00", "06:00"),
]

MARIADB_SCHEMA_FILE = BASE_DIR / "database" / "mariadb_schema.sql"

SQLITE_SCHEMA_SQL = """
DROP INDEX IF EXISTS idx_sessions_user;
DROP TABLE IF EXISTS sessions;

CREATE TABLE IF NOT EXISTS departments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    code TEXT NOT NULL UNIQUE,
    description TEXT,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS main_departments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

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

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'supervisor')),
    department_id INTEGER,
    main_department_id INTEGER,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE SET NULL,
    FOREIGN KEY (main_department_id) REFERENCES main_departments(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS shift_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    log_id TEXT,
    department_id INTEGER NOT NULL,
    sub_department_id INTEGER,
    shift_id INTEGER,
    shift_date TEXT NOT NULL,
    shift_type TEXT NOT NULL CHECK (shift_type IN ('first', 'second', 'third')),
    supervisor_id INTEGER NOT NULL,
    task_description TEXT NOT NULL,
    target_description TEXT NOT NULL,
    briefing_summary TEXT NOT NULL,
    target_outcome TEXT NOT NULL CHECK (target_outcome IN ('achieved', 'not_achieved')),
    reason_not_achieved TEXT,
    responsible_person TEXT,
    next_shift_instructions TEXT,
    handover_status TEXT NOT NULL DEFAULT 'pending' CHECK (handover_status IN ('none', 'pending', 'acknowledged')),
    acknowledge_to_supervisor_id INTEGER,
    acknowledged_by_supervisor_id INTEGER,
    acknowledged_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE RESTRICT,
    FOREIGN KEY (sub_department_id) REFERENCES sub_departments(id) ON DELETE RESTRICT,
    FOREIGN KEY (shift_id) REFERENCES shifts(id) ON DELETE RESTRICT,
    FOREIGN KEY (supervisor_id) REFERENCES users(id) ON DELETE RESTRICT,
    FOREIGN KEY (acknowledge_to_supervisor_id) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (acknowledged_by_supervisor_id) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS shift_log_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shift_log_id INTEGER NOT NULL,
    task_order INTEGER NOT NULL DEFAULT 1,
    task_description TEXT NOT NULL,
    target_description TEXT NOT NULL,
    target_outcome TEXT NOT NULL CHECK (target_outcome IN ('achieved', 'not_achieved')),
    reason_not_achieved TEXT,
    responsible_person TEXT,
    next_shift_instructions TEXT,
    kpi_name TEXT,
    target_value REAL,
    actual_value REAL,
    measurement_direction TEXT NOT NULL DEFAULT 'higher_is_better',
    corrective_action TEXT,
    target_completion_date TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (shift_log_id) REFERENCES shift_logs(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS handover_acknowledgements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_shift_log_id INTEGER NOT NULL UNIQUE,
    acknowledging_shift_log_id INTEGER NOT NULL,
    acknowledged_by_supervisor_id INTEGER NOT NULL,
    acknowledged_at TEXT NOT NULL,
    acknowledgement_notes TEXT,
    FOREIGN KEY (source_shift_log_id) REFERENCES shift_logs(id) ON DELETE CASCADE,
    FOREIGN KEY (acknowledging_shift_log_id) REFERENCES shift_logs(id) ON DELETE CASCADE,
    FOREIGN KEY (acknowledged_by_supervisor_id) REFERENCES users(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS admin_comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shift_log_id INTEGER NOT NULL,
    admin_id INTEGER NOT NULL,
    comment_text TEXT NOT NULL CHECK (length(trim(comment_text)) > 0),
    created_at TEXT NOT NULL,
    FOREIGN KEY (shift_log_id) REFERENCES shift_logs(id) ON DELETE CASCADE,
    FOREIGN KEY (admin_id) REFERENCES users(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,
    entity_id INTEGER,
    action TEXT NOT NULL,
    actor_user_id INTEGER,
    actor_username TEXT NOT NULL,
    ip_address TEXT,
    previous_state TEXT,
    new_state TEXT,
    timestamp TEXT NOT NULL
);

CREATE TRIGGER IF NOT EXISTS trg_audit_logs_no_update
BEFORE UPDATE ON audit_logs
BEGIN
    SELECT RAISE(ABORT, 'Audit logs are immutable and cannot be updated.');
END;

CREATE TRIGGER IF NOT EXISTS trg_audit_logs_no_delete
BEFORE DELETE ON audit_logs
BEGIN
    SELECT RAISE(ABORT, 'Audit logs are immutable and cannot be deleted.');
END;

CREATE INDEX IF NOT EXISTS idx_shift_logs_dept_date ON shift_logs(department_id, shift_date DESC);
CREATE INDEX IF NOT EXISTS idx_shift_logs_supervisor ON shift_logs(supervisor_id);
CREATE INDEX IF NOT EXISTS idx_shift_logs_outcome ON shift_logs(target_outcome, handover_status);
CREATE INDEX IF NOT EXISTS idx_shift_log_tasks_log_id ON shift_log_tasks(shift_log_id);
"""


def _init_sqlite_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SQLITE_SCHEMA_SQL)
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for name, code, desc in DEFAULT_DEPARTMENTS:
        conn.execute(
            """
            INSERT OR IGNORE INTO departments (name, code, description, is_active, created_at)
            VALUES (?, ?, ?, 1, ?);
            """,
            (name, code, desc, now_utc),
        )
    for sname, scode, stime, etime in DEFAULT_SHIFTS:
        conn.execute(
            """
            INSERT OR IGNORE INTO shifts (shift_name, shift_code, start_time, end_time, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, 1, ?, ?);
            """,
            (sname, scode, stime, etime, now_utc, now_utc),
        )
    for mname, mdesc, sub_list in DEFAULT_MAIN_DEPARTMENTS:
        conn.execute(
            """
            INSERT OR IGNORE INTO main_departments (name, description, is_active, created_at, updated_at)
            VALUES (?, ?, 1, ?, ?);
            """,
            (mname, mdesc, now_utc, now_utc),
        )
        cur = conn.execute("SELECT id FROM main_departments WHERE name = ?", (mname,))
        row = cur.fetchone()
        if row:
            mid = row["id"] if isinstance(row, dict) else row[0]
            for sub_name, sub_desc in sub_list:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO sub_departments (main_department_id, name, description, is_active, created_at, updated_at)
                    VALUES (?, ?, ?, 1, ?, ?);
                    """,
                    (mid, sub_name, sub_desc, now_utc, now_utc),
                )
    conn.commit()


def _init_mariadb(conn) -> None:
    if MARIADB_SCHEMA_FILE.exists():
        with open(MARIADB_SCHEMA_FILE, "r", encoding="utf-8") as f:
            full_sql = f.read()

        # Split DDL statements, excluding DELIMITER triggers which are applied directly
        ddl_parts = full_sql.split("DELIMITER //")
        table_ddl = ddl_parts[0]

        # Execute table DDL statements
        statements = [stmt.strip() for stmt in table_ddl.split(";") if stmt.strip()]
        for stmt in statements:
            # Skip session SET statements if any
            if stmt.upper().startswith("SET "):
                continue
            conn.execute(stmt)

        # Ensure triggers exist
        try:
            conn.execute("DROP TRIGGER IF EXISTS trg_audit_logs_no_update;")
            conn.execute("""
                CREATE TRIGGER trg_audit_logs_no_update
                BEFORE UPDATE ON audit_logs
                FOR EACH ROW
                BEGIN
                    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Audit logs are immutable and cannot be updated.';
                END;
            """)
        except Exception:
            pass

        try:
            conn.execute("DROP TRIGGER IF EXISTS trg_audit_logs_no_delete;")
            conn.execute("""
                CREATE TRIGGER trg_audit_logs_no_delete
                BEFORE DELETE ON audit_logs
                FOR EACH ROW
                BEGIN
                    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Audit logs are immutable and cannot be deleted.';
                END;
            """)
        except Exception:
            pass

    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for name, code, desc in DEFAULT_DEPARTMENTS:
        conn.execute(
            """
            INSERT IGNORE INTO departments (name, code, description, is_active, created_at)
            VALUES (?, ?, ?, 1, ?);
            """,
            (name, code, desc, now_utc),
        )
    for sname, scode, stime, etime in DEFAULT_SHIFTS:
        conn.execute(
            """
            INSERT IGNORE INTO shifts (shift_name, shift_code, start_time, end_time, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, 1, ?, ?);
            """,
            (sname, scode, stime, etime, now_utc, now_utc),
        )
    for mname, mdesc, sub_list in DEFAULT_MAIN_DEPARTMENTS:
        conn.execute(
            """
            INSERT IGNORE INTO main_departments (name, description, is_active, created_at, updated_at)
            VALUES (?, ?, 1, ?, ?);
            """,
            (mname, mdesc, now_utc, now_utc),
        )
        cur = conn.execute("SELECT id FROM main_departments WHERE name = ?", (mname,))
        row = cur.fetchone()
        if row:
            mid = row["id"]
            for sub_name, sub_desc in sub_list:
                conn.execute(
                    """
                    INSERT IGNORE INTO sub_departments (main_department_id, name, description, is_active, created_at, updated_at)
                    VALUES (?, ?, ?, 1, ?, ?);
                    """,
                    (mid, sub_name, sub_desc, now_utc, now_utc),
                )
    conn.commit()


def init_database(db_target: Optional[str] = None) -> None:
    """Initializes schema and seeds default departments if empty."""
    with get_db_connection(db_target) as conn:
        if _is_sqlite_target(db_target):
            _init_sqlite_db(conn)
        else:
            _init_mariadb(conn)
    # Apply migration 003 updates if columns missing
    try:
        from backend.scripts.apply_migration_003 import apply_migration
        apply_migration(db_target)
    except Exception as e:
        pass


def reset_test_database(db_target: str = "shift_logbook_test") -> None:
    """Resets the isolated test database by truncating tables and seeding default departments."""
    init_database(db_target)
    with get_db_connection(db_target) as conn:
        conn.execute("SET FOREIGN_KEY_CHECKS = 0;")
        for table in [
            "admin_comments",
            "handover_acknowledgements",
            "shift_log_tasks",
            "shift_logs",
            "audit_logs",
            "sessions",
            "users",
            "sub_departments",
            "main_departments",
            "shifts",
            "departments",
        ]:
            try:
                conn.execute(f"TRUNCATE TABLE `{table}`;")
            except Exception:
                pass
        conn.execute("SET FOREIGN_KEY_CHECKS = 1;")

        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        for name, code, desc in DEFAULT_DEPARTMENTS:
            conn.execute(
                """
                INSERT INTO departments (name, code, description, is_active, created_at)
                VALUES (%s, %s, %s, 1, %s);
                """,
                (name, code, desc, now_utc),
            )
        for sname, scode, stime, etime in DEFAULT_SHIFTS:
            conn.execute(
                """
                INSERT INTO shifts (shift_name, shift_code, start_time, end_time, is_active, created_at, updated_at)
                VALUES (%s, %s, %s, %s, 1, %s, %s);
                """,
                (sname, scode, stime, etime, now_utc, now_utc),
            )
        for mname, mdesc, sub_list in DEFAULT_MAIN_DEPARTMENTS:
            conn.execute(
                """
                INSERT INTO main_departments (name, description, is_active, created_at, updated_at)
                VALUES (%s, %s, 1, %s, %s);
                """,
                (mname, mdesc, now_utc, now_utc),
            )
            cur = conn.execute("SELECT id FROM main_departments WHERE name = %s", (mname,))
            row = cur.fetchone()
            if row:
                mid = row["id"]
                for sub_name, sub_desc in sub_list:
                    conn.execute(
                        """
                        INSERT INTO sub_departments (main_department_id, name, description, is_active, created_at, updated_at)
                        VALUES (%s, %s, %s, 1, %s, %s);
                        """,
                        (mid, sub_name, sub_desc, now_utc, now_utc),
                    )
        conn.commit()


initialize_database = init_database


if __name__ == "__main__":
    init_database()
    print("[INIT] Database initialized and default departments seeded successfully in MariaDB 13.0.2.")
