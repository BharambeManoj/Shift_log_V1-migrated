-- Migration 002: Add acknowledge_to_supervisor_id to shift_logs
PRAGMA foreign_keys = ON;

ALTER TABLE shift_logs ADD COLUMN acknowledge_to_supervisor_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL;
CREATE INDEX IF NOT EXISTS idx_shift_logs_ack_to ON shift_logs(acknowledge_to_supervisor_id);
