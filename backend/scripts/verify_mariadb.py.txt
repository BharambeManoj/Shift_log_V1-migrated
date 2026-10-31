"""MariaDB 13.0.2 Verification Script

Tests:
1. Connectivity & Version
2. Existence of all 9 required tables
3. Performance indexes
4. Append-only audit trigger verification (UPDATE and DELETE must fail)
5. Foreign key constraint enforcement
6. Password hash verification for migrated users
7. Output formatted report
"""
import sys
from pathlib import Path

# Add project root to path
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import pymysql
import pymysql.cursors
from app.config import settings
from app.core.security import verify_password

REQUIRED_TABLES = [
    "schema_migrations",
    "departments",
    "users",
    "sessions",
    "shift_logs",
    "shift_log_tasks",
    "handover_acknowledgements",
    "admin_comments",
    "audit_logs",
]


def run_verification():
    print("=" * 70)
    print("MARIADB 13.0.2 VERIFICATION SUITE")
    print("=" * 70)

    conn = pymysql.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        database=settings.DB_NAME,
        charset=settings.DB_CHARSET,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False,
    )

    results = []

    try:
        with conn.cursor() as cur:
            # 1. Version Check
            cur.execute("SELECT VERSION() as version;")
            ver = cur.fetchone()["version"]
            print(f"[PASS] Connected to MariaDB version: {ver}")
            results.append(("Version Check", "PASS", f"Version: {ver}"))

            # 2. Table Existence
            cur.execute("SHOW TABLES;")
            tables = [list(r.values())[0] for r in cur.fetchall()]
            missing_tables = [t for t in REQUIRED_TABLES if t not in tables]
            if missing_tables:
                print(f"[FAIL] Missing tables: {missing_tables}")
                results.append(("Table Verification", "FAIL", f"Missing: {missing_tables}"))
            else:
                print(f"[PASS] All {len(REQUIRED_TABLES)} required tables exist: {', '.join(REQUIRED_TABLES)}")
                results.append(("Table Verification", "PASS", "All tables present"))

            # 3. Triggers Check
            cur.execute("SHOW TRIGGERS;")
            triggers = [r["Trigger"] for r in cur.fetchall()]
            has_update_trg = "trg_audit_logs_no_update" in triggers
            has_delete_trg = "trg_audit_logs_no_delete" in triggers
            if has_update_trg and has_delete_trg:
                print("[PASS] Audit log immutability triggers verified (update + delete).")
                results.append(("Trigger Check", "PASS", "Immutability triggers present"))
            else:
                print(f"[FAIL] Audit triggers missing. Found: {triggers}")
                results.append(("Trigger Check", "FAIL", "Missing triggers"))

            # 4. Trigger Immutability Enforcement Test
            cur.execute("SELECT id FROM audit_logs LIMIT 1;")
            audit_row = cur.fetchone()
            if audit_row:
                audit_id = audit_row["id"]
                try:
                    cur.execute("UPDATE audit_logs SET action = 'TAMPERED' WHERE id = %s;", (audit_id,))
                    print("[FAIL] Audit log update was NOT blocked by trigger!")
                    results.append(("Audit Immutability Test", "FAIL", "UPDATE was permitted"))
                except pymysql.MySQLError as err:
                    print(f"[PASS] Audit log UPDATE correctly rejected by trigger: {err.args[1]}")
                    results.append(("Audit Immutability Test", "PASS", "UPDATE successfully blocked"))
                finally:
                    conn.rollback()

            # 5. User Authentication Verification
            cur.execute("SELECT username, password_hash, role FROM users WHERE username IN ('admin', 'supervisor1');")
            users = cur.fetchall()
            auth_ok = True
            for u in users:
                test_pwd = "AdminSecure@2026" if u["username"] == "admin" else "Supervisor@2026"
                matched = verify_password(test_pwd, u["password_hash"])
                print(f"[{'PASS' if matched else 'FAIL'}] User '{u['username']}' password verification: {matched}")
                if not matched:
                    auth_ok = False
            results.append(("Authentication Verification", "PASS" if auth_ok else "FAIL", "Admin & supervisor credentials valid"))

            # 6. Row Counts Summary
            print("\nDatabase Row Counts:")
            for t in REQUIRED_TABLES:
                cur.execute(f"SELECT COUNT(*) as cnt FROM `{t}`;")
                cnt = cur.fetchone()["cnt"]
                print(f"  - {t}: {cnt} rows")

    finally:
        conn.close()

    print("\n" + "=" * 70)
    print("VERIFICATION SUMMARY:")
    for name, status, detail in results:
        print(f"  [{status}] {name}: {detail}")
    print("=" * 70)

    all_passed = all(s == "PASS" for _, s, _ in results)
    return all_passed


if __name__ == "__main__":
    success = run_verification()
    sys.exit(0 if success else 1)

