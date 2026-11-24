"""First-Administrator Bootstrap Script

Allows secure, offline creation of the initial root administrator account.
Prevents public administrator self-registration.
"""
import argparse
import getpass
import re
import sys
from datetime import datetime, timezone
from typing import Optional
from .connection import get_db_transaction, get_db_connection
from .init_db import init_database
from ..core.security import hash_password


def validate_password_strength(password: str) -> None:
    """Enforces strict password complexity rules."""
    if len(password) < 10:
        raise ValueError("Password must be at least 10 characters long.")
    if not re.search(r"[A-Z]", password):
        raise ValueError("Password must contain at least one uppercase letter.")
    if not re.search(r"[a-z]", password):
        raise ValueError("Password must contain at least one lowercase letter.")
    if not re.search(r"[0-9]", password):
        raise ValueError("Password must contain at least one number.")
    if not re.search(r"[\W_]", password):
        raise ValueError("Password must contain at least one special character.")


def bootstrap_admin(
    username: str,
    full_name: str,
    password: str,
    db_path: Optional[str] = None
) -> int:
    """Creates the initial admin account if one does not already exist."""
    init_database(db_path)
    validate_password_strength(password)
    
    clean_username = username.strip().lower()
    if not clean_username:
        raise ValueError("Username cannot be empty.")

    with get_db_connection(db_path) as conn:
        existing_admin = conn.execute(
            "SELECT id, username FROM users WHERE role = 'admin' LIMIT 1;"
        ).fetchone()
        if existing_admin:
            raise RuntimeError(
                f"An administrator account already exists ('{existing_admin['username']}'). "
                "Additional administrators must be created through the admin management console."
            )

        existing_user = conn.execute(
            "SELECT id FROM users WHERE username = ?;", (clean_username,)
        ).fetchone()
        if existing_user:
            raise ValueError(f"Username '{clean_username}' is already in use.")

    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    hashed_pwd = hash_password(password)

    with get_db_transaction(db_path) as conn:
        cursor = conn.execute("""
            INSERT INTO users (username, password_hash, full_name, role, department_id, is_active, created_at, updated_at)
            VALUES (?, ?, ?, 'admin', NULL, 1, ?, ?);
        """, (clean_username, hashed_pwd, full_name.strip(), now_utc, now_utc))
        admin_id = cursor.lastrowid

        # Insert audit log record
        conn.execute("""
            INSERT INTO audit_logs (entity_type, entity_id, action, actor_user_id, actor_username, ip_address, previous_state, new_state, timestamp)
            VALUES ('user', ?, 'CREATE', ?, ?, '127.0.0.1', NULL, '{\"role\":\"admin\",\"action\":\"bootstrap\"}', ?);
        """, (admin_id, admin_id, clean_username, now_utc))

    print(f"[BOOTSTRAP] Successfully created initial administrator '{clean_username}' (ID: {admin_id}).")
    return admin_id


def main():
    parser = argparse.ArgumentParser(description="Bootstrap initial administrator account.")
    parser.add_argument("--username", help="Administrator username", default=None)
    parser.add_argument("--name", help="Administrator full name", default=None)
    parser.add_argument("--password", help="Administrator password (optional, prompt used if omitted)", default=None)
    args = parser.parse_args()

    username = args.username or input("Enter administrator username [admin]: ").strip() or "admin"
    full_name = args.name or input("Enter administrator full name [System Administrator]: ").strip() or "System Administrator"
    
    if args.password:
        password = args.password
    else:
        password = getpass.getpass("Enter administrator password: ")
        confirm_password = getpass.getpass("Confirm administrator password: ")
        if password != confirm_password:
            print("[ERROR] Passwords do not match.", file=sys.stderr)
            sys.exit(1)

    try:
        bootstrap_admin(username, full_name, password)
    except Exception as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
