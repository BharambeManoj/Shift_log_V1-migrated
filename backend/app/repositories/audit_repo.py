"""Audit Log Repository

Appends and queries tamper-resistant audit events.
"""
import json
import sqlite3
from typing import List, Optional, Any, Dict


class AuditRepository:
    @staticmethod
    def log(
        conn: sqlite3.Connection,
        entity_type: str,
        entity_id: int,
        action: str,
        actor_user_id: Optional[int],
        actor_username: str,
        ip_address: Optional[str],
        previous_state: Optional[Dict[str, Any]],
        new_state: Optional[Dict[str, Any]],
        timestamp: str
    ) -> int:
        query = """
            INSERT INTO audit_logs (
                entity_type, entity_id, action, actor_user_id, actor_username,
                ip_address, previous_state, new_state, timestamp
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """
        prev_str = json.dumps(previous_state) if previous_state is not None else None
        new_str = json.dumps(new_state) if new_state is not None else None

        cursor = conn.execute(query, (
            entity_type,
            entity_id,
            action,
            actor_user_id,
            actor_username,
            ip_address,
            prev_str,
            new_str,
            timestamp
        ))
        return cursor.lastrowid

    @staticmethod
    def list_all(
        conn: sqlite3.Connection,
        entity_type: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[sqlite3.Row]:
        if entity_type:
            query = """
                SELECT id, entity_type, entity_id, action, actor_user_id, actor_username,
                       ip_address, previous_state, new_state, timestamp
                FROM audit_logs
                WHERE entity_type = ?
                ORDER BY timestamp DESC
                LIMIT ? OFFSET ?;
            """
            return conn.execute(query, (entity_type, limit, offset)).fetchall()
        else:
            query = """
                SELECT id, entity_type, entity_id, action, actor_user_id, actor_username,
                       ip_address, previous_state, new_state, timestamp
                FROM audit_logs
                ORDER BY timestamp DESC
                LIMIT ? OFFSET ?;
            """
            return conn.execute(query, (limit, offset)).fetchall()
