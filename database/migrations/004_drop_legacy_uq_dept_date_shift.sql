-- ============================================================================
-- Migration 004: Drop legacy uq_dept_date_shift on shift_logs
-- Allows independent shift logs for different sub-departments under the same department
-- ============================================================================

ALTER TABLE shift_logs DROP INDEX uq_dept_date_shift;
