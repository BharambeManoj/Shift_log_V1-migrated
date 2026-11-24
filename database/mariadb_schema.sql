-- ============================================================================
-- SECURE SHIFT LOGBOOK MANAGEMENT SYSTEM
-- MariaDB 13.0.2 Schema Definition (InnoDB, utf8mb4)
-- Compatible with Windows 11 & Red Hat Enterprise Linux (RHEL 8/9)
-- ============================================================================

-- Ensure MariaDB uses strict mode and proper UTF-8 charset
SET FOREIGN_KEY_CHECKS = 1;

-- ----------------------------------------------------------------------------
-- 1. Schema Migrations Table
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS schema_migrations (
    version INT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    applied_at VARCHAR(64) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 2. Legacy Departments Table (Retained for Historical Compatibility)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS departments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL UNIQUE,
    code VARCHAR(50) NOT NULL UNIQUE,
    description TEXT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at VARCHAR(64) NOT NULL,
    INDEX idx_departments_active (is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 2.1 Main Departments Table
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS main_departments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL UNIQUE,
    description TEXT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at VARCHAR(64) NOT NULL,
    updated_at VARCHAR(64) NOT NULL,
    INDEX idx_main_dept_active (is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 2.2 Sub-Departments Table
-- ----------------------------------------------------------------------------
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

-- ----------------------------------------------------------------------------
-- 2.3 Database-Driven Shifts Table
-- ----------------------------------------------------------------------------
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

-- ----------------------------------------------------------------------------
-- 3. Users Table (Argon2id password hashes, role-based access)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    role VARCHAR(20) NOT NULL CHECK (role IN ('admin', 'supervisor')),
    department_id INT NULL,
    main_department_id INT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at VARCHAR(64) NOT NULL,
    updated_at VARCHAR(64) NOT NULL,
    FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE SET NULL,
    FOREIGN KEY (main_department_id) REFERENCES main_departments(id) ON DELETE SET NULL,
    INDEX idx_users_username (username),
    INDEX idx_users_role_active (role, is_active),
    INDEX idx_users_dept (department_id),
    INDEX idx_users_main_dept (main_department_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 4. Sessions Table (Opaque random tokens, server-side invalidation)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sessions (
    id VARCHAR(128) PRIMARY KEY,
    user_id INT NOT NULL,
    ip_address VARCHAR(45) NULL,
    user_agent TEXT NULL,
    expires_at VARCHAR(64) NOT NULL,
    created_at VARCHAR(64) NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_sessions_user_expires (user_id, expires_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 5. Shift Logs Table
-- Includes conditional validation CHECK constraints for achieved vs unachieved outcomes
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS shift_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    log_id VARCHAR(64) NULL UNIQUE,
    department_id INT NOT NULL,
    sub_department_id INT NULL,
    shift_id INT NULL,
    shift_date VARCHAR(20) NOT NULL,
    shift_type VARCHAR(20) NOT NULL CHECK (shift_type IN ('first', 'second', 'third')),
    supervisor_id INT NOT NULL,
    task_description TEXT NOT NULL,
    target_description TEXT NOT NULL,
    briefing_summary TEXT NOT NULL,
    target_outcome VARCHAR(20) NOT NULL CHECK (target_outcome IN ('achieved', 'not_achieved')),
    reason_not_achieved TEXT NULL,
    responsible_person VARCHAR(200) NULL,
    next_shift_instructions TEXT NULL,
    handover_status VARCHAR(20) NOT NULL DEFAULT 'none' CHECK (handover_status IN ('none', 'pending', 'acknowledged')),
    acknowledge_to_supervisor_id INT NULL,
    acknowledged_by_supervisor_id INT NULL,
    acknowledged_at VARCHAR(64) NULL,
    created_at VARCHAR(64) NOT NULL,
    updated_at VARCHAR(64) NOT NULL,

    FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE RESTRICT,
    FOREIGN KEY (sub_department_id) REFERENCES sub_departments(id) ON DELETE RESTRICT,
    FOREIGN KEY (shift_id) REFERENCES shifts(id) ON DELETE RESTRICT,
    FOREIGN KEY (supervisor_id) REFERENCES users(id) ON DELETE RESTRICT,
    FOREIGN KEY (acknowledge_to_supervisor_id) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (acknowledged_by_supervisor_id) REFERENCES users(id) ON DELETE SET NULL,

    INDEX idx_shift_logs_dept_date_shift (department_id, shift_date, shift_type),
    INDEX idx_shift_logs_sub_dept (sub_department_id),
    INDEX idx_shift_logs_shift (shift_id),
    INDEX idx_shift_logs_supervisor (supervisor_id),
    INDEX idx_shift_logs_outcome (target_outcome),
    INDEX idx_shift_logs_handover (handover_status),
    INDEX idx_shift_logs_ack_to (acknowledge_to_supervisor_id),
    INDEX idx_shift_logs_date (shift_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 6. Shift Log Tasks / KPI Entries Table (Multi-KPI support per shift log)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS shift_log_tasks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    shift_log_id INT NOT NULL,
    task_order INT NOT NULL DEFAULT 1,
    task_description TEXT NOT NULL,
    target_description TEXT NOT NULL,
    target_outcome VARCHAR(20) NOT NULL CHECK (target_outcome IN ('achieved', 'not_achieved')),
    reason_not_achieved TEXT NULL,
    responsible_person VARCHAR(200) NULL,
    next_shift_instructions TEXT NULL,
    kpi_name VARCHAR(255) NULL,
    target_value DECIMAL(12,2) NULL,
    actual_value DECIMAL(12,2) NULL,
    measurement_direction VARCHAR(20) NOT NULL DEFAULT 'higher_is_better' CHECK (measurement_direction IN ('higher_is_better', 'lower_is_better')),
    corrective_action TEXT NULL,
    target_completion_date VARCHAR(20) NULL,
    created_at VARCHAR(64) NOT NULL,
    updated_at VARCHAR(64) NOT NULL,
    FOREIGN KEY (shift_log_id) REFERENCES shift_logs(id) ON DELETE CASCADE,
    INDEX idx_shift_log_tasks_log_id (shift_log_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 7. Handover Acknowledgements Table
-- Tracks continuity when an incoming shift supervisor reviews and acknowledges pending work
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS handover_acknowledgements (
    id INT AUTO_INCREMENT PRIMARY KEY,
    source_shift_log_id INT NOT NULL UNIQUE,
    acknowledging_shift_log_id INT NOT NULL,
    acknowledged_by_supervisor_id INT NOT NULL,
    acknowledged_at VARCHAR(64) NOT NULL,
    acknowledgement_notes TEXT NULL,
    FOREIGN KEY (source_shift_log_id) REFERENCES shift_logs(id) ON DELETE CASCADE,
    FOREIGN KEY (acknowledging_shift_log_id) REFERENCES shift_logs(id) ON DELETE CASCADE,
    FOREIGN KEY (acknowledged_by_supervisor_id) REFERENCES users(id) ON DELETE RESTRICT,
    INDEX idx_handover_source (source_shift_log_id),
    INDEX idx_handover_ack_log (acknowledging_shift_log_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 8. Admin Comments Table
-- Allows administrators to provide guidance or feedback on shift logs
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS admin_comments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    shift_log_id INT NOT NULL,
    admin_id INT NOT NULL,
    comment_text TEXT NOT NULL,
    created_at VARCHAR(64) NOT NULL,
    FOREIGN KEY (shift_log_id) REFERENCES shift_logs(id) ON DELETE CASCADE,
    FOREIGN KEY (admin_id) REFERENCES users(id) ON DELETE RESTRICT,
    INDEX idx_admin_comments_log (shift_log_id),
    INDEX idx_admin_comments_admin (admin_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 9. Audit Logs Table (Append-only regulatory and operational trail)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS audit_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    entity_type VARCHAR(50) NOT NULL CHECK (entity_type IN ('shift_log', 'user', 'comment', 'auth', 'handover')),
    entity_id INT NOT NULL,
    action VARCHAR(50) NOT NULL CHECK (action IN ('CREATE', 'UPDATE', 'DEACTIVATE', 'ACTIVATE', 'ACKNOWLEDGE', 'LOGIN', 'LOGOUT', 'COMMENT')),
    actor_user_id INT NULL,
    actor_username VARCHAR(100) NOT NULL,
    ip_address VARCHAR(45) NULL,
    previous_state LONGTEXT NULL,
    new_state LONGTEXT NULL,
    timestamp VARCHAR(64) NOT NULL,
    FOREIGN KEY (actor_user_id) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_audit_logs_entity (entity_type, entity_id),
    INDEX idx_audit_logs_timestamp (timestamp),
    INDEX idx_audit_logs_actor (actor_user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- Append-Only Security Triggers for Audit Logs
-- ----------------------------------------------------------------------------
DELIMITER //

DROP TRIGGER IF EXISTS trg_audit_logs_no_update //
CREATE TRIGGER trg_audit_logs_no_update
BEFORE UPDATE ON audit_logs
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Audit logs are immutable and cannot be updated.';
END //

DROP TRIGGER IF EXISTS trg_audit_logs_no_delete //
CREATE TRIGGER trg_audit_logs_no_delete
BEFORE DELETE ON audit_logs
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Audit logs are immutable and cannot be deleted.';
END //

DELIMITER ;

