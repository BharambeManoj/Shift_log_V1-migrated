-- Migration 001: Initial Schema
-- Migration Version: 1
-- Applied to empty SQLite database

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    applied_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS departments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    code TEXT NOT NULL UNIQUE,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_departments_active ON departments(is_active);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'supervisor')),
    department_id INTEGER NULL REFERENCES departments(id) ON DELETE RESTRICT,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
CREATE INDEX IF NOT EXISTS idx_users_role_active ON users(role, is_active);
CREATE INDEX IF NOT EXISTS idx_users_dept ON users(department_id);

CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    ip_address TEXT NULL,
    user_agent TEXT NULL,
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_sessions_user_expires ON sessions(user_id, expires_at);

CREATE TABLE IF NOT EXISTS shift_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    department_id INTEGER NOT NULL REFERENCES departments(id) ON DELETE RESTRICT,
    shift_date TEXT NOT NULL CHECK (shift_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    shift_type TEXT NOT NULL CHECK (shift_type IN ('first', 'second', 'third')),
    supervisor_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    task_description TEXT NOT NULL CHECK (length(trim(task_description)) > 0),
    target_description TEXT NOT NULL CHECK (length(trim(target_description)) > 0),
    briefing_summary TEXT NOT NULL CHECK (length(trim(briefing_summary)) > 0),
    target_outcome TEXT NOT NULL CHECK (target_outcome IN ('achieved', 'not_achieved')),
    reason_not_achieved TEXT NULL,
    responsible_person TEXT NULL,
    next_shift_instructions TEXT NULL,
    handover_status TEXT NOT NULL DEFAULT 'none' CHECK (handover_status IN ('none', 'pending', 'acknowledged')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    
    CONSTRAINT chk_target_outcome_fields CHECK (
        (target_outcome = 'achieved') OR 
        (target_outcome = 'not_achieved' AND 
         reason_not_achieved IS NOT NULL AND length(trim(reason_not_achieved)) > 0 AND
         responsible_person IS NOT NULL AND length(trim(responsible_person)) > 0 AND
         next_shift_instructions IS NOT NULL AND length(trim(next_shift_instructions)) > 0)
    )
);

CREATE INDEX IF NOT EXISTS idx_shift_logs_dept_date_shift ON shift_logs(department_id, shift_date, shift_type);
CREATE INDEX IF NOT EXISTS idx_shift_logs_supervisor ON shift_logs(supervisor_id);
CREATE INDEX IF NOT EXISTS idx_shift_logs_outcome ON shift_logs(target_outcome);
CREATE INDEX IF NOT EXISTS idx_shift_logs_handover ON shift_logs(handover_status);
CREATE INDEX IF NOT EXISTS idx_shift_logs_date ON shift_logs(shift_date);

CREATE TABLE IF NOT EXISTS handover_acknowledgements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_shift_log_id INTEGER NOT NULL REFERENCES shift_logs(id) ON DELETE RESTRICT,
    acknowledging_shift_log_id INTEGER NOT NULL REFERENCES shift_logs(id) ON DELETE RESTRICT,
    acknowledged_by_supervisor_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    acknowledged_at TEXT NOT NULL,
    acknowledgement_notes TEXT NULL,
    CONSTRAINT uq_handover_pair UNIQUE (source_shift_log_id, acknowledging_shift_log_id)
);

CREATE INDEX IF NOT EXISTS idx_handover_source ON handover_acknowledgements(source_shift_log_id);
CREATE INDEX IF NOT EXISTS idx_handover_ack_log ON handover_acknowledgements(acknowledging_shift_log_id);

CREATE TABLE IF NOT EXISTS admin_comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shift_log_id INTEGER NOT NULL REFERENCES shift_logs(id) ON DELETE CASCADE,
    admin_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    comment_text TEXT NOT NULL CHECK (length(trim(comment_text)) > 0),
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_admin_comments_log ON admin_comments(shift_log_id);
CREATE INDEX IF NOT EXISTS idx_admin_comments_admin ON admin_comments(admin_id);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL CHECK (entity_type IN ('shift_log', 'user', 'comment', 'auth', 'handover')),
    entity_id INTEGER NOT NULL,
    action TEXT NOT NULL CHECK (action IN ('CREATE', 'UPDATE', 'DEACTIVATE', 'ACTIVATE', 'ACKNOWLEDGE', 'LOGIN', 'LOGOUT', 'COMMENT')),
    actor_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
    actor_username TEXT NOT NULL,
    ip_address TEXT NULL,
    previous_state TEXT NULL,
    new_state TEXT NULL,
    timestamp TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_audit_logs_entity ON audit_logs(entity_type, entity_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_timestamp ON audit_logs(timestamp);
CREATE INDEX IF NOT EXISTS idx_audit_logs_actor ON audit_logs(actor_user_id);

-- Record migration 001
INSERT OR IGNORE INTO schema_migrations (version, name, applied_at)
VALUES (1, '001_initial_schema', strftime('%Y-%m-%dT%H:%M:%SZ', 'now'));
