"""Interactive Database Shell for MariaDB 13.0.2 (PowerShell)

Usage:
    backend\.venv\Scripts\python db_shell.py
"""
import sys
from pathlib import Path

# Add backend to path
BACKEND_DIR = Path(__file__).resolve().parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import pymysql
import pymysql.cursors
from app.config import settings


def print_table(headers, rows):
    if not headers:
        return
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, val in enumerate(row):
            str_val = str(val) if val is not None else "NULL"
            col_widths[i] = max(col_widths[i], len(str_val))

    header_line = " | ".join(h.ljust(col_widths[i]) for i, h in enumerate(headers))
    sep_line = "-+-".join("-" * col_widths[i] for i in range(len(headers)))
    print(header_line)
    print(sep_line)
    for row in rows:
        print(" | ".join((str(val) if val is not None else "NULL").ljust(col_widths[i]) for i, val in enumerate(row)))
    print(f"({len(rows)} row{'s' if len(rows) != 1 else ''})\n")


def main():
    print(f"Connecting to MariaDB: {settings.DB_USER}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME} ...")
    try:
        conn = pymysql.connect(
            host=settings.DB_HOST,
            port=settings.DB_PORT,
            user=settings.DB_USER,
            password=settings.DB_PASSWORD,
            database=settings.DB_NAME,
            charset=settings.DB_CHARSET,
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=True,
        )
    except Exception as e:
        print(f"[ERROR] Could not connect to MariaDB: {e}")
        sys.exit(1)

    print("Connected to MariaDB 13.0.2 successfully!")
    print("Commands:")
    print("  SHOW TABLES;         List all tables")
    print("  DESCRIBE <table_name>; Show table schema")
    print("  SELECT ... ;         Execute SQL query")
    print("  exit / quit          Exit the shell\n")

    cursor = conn.cursor()

    while True:
        try:
            line = input("ShiftLogDB> ").strip()
            if not line:
                continue
            if line.lower() in ("exit", "quit", "exit;", "quit;", ".exit", ".quit"):
                print("Exiting.")
                break
            if line.lower() in (".tables", "show tables"):
                line = "SHOW TABLES;"
            if line.startswith(".schema"):
                parts = line.split(maxsplit=1)
                tbl = parts[1] if len(parts) > 1 else None
                line = f"DESCRIBE `{tbl}`;" if tbl else "SHOW TABLES;"

            # Adapt ? placeholders to %s
            adapted_line = line.replace("?", "%s")
            cursor.execute(adapted_line)

            if cursor.description:
                headers = [d[0] for d in cursor.description]
                raw_rows = cursor.fetchall()
                rows = [[r[h] for h in headers] for r in raw_rows]
                print_table(headers, rows)
            else:
                print(f"Query OK. ({cursor.rowcount} row{'s' if cursor.rowcount != 1 else ''} affected)\n")
        except KeyboardInterrupt:
            print("\nExiting.")
            break
        except Exception as e:
            print(f"[ERROR] {e}\n")

    conn.close()


if __name__ == "__main__":
    main()

