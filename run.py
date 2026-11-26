#!/usr/bin/env python3
"""
================================================================================
Bosch Shift Logbook Management System (ShiftLog Pro)
Unified Application Startup Script
================================================================================

This is the single entry point for running the entire ShiftLog application on
the production Linux VM (as well as development environments).

Executing:
    python run.py

Automatically starts:
  1. The production FastAPI backend and all REST API endpoints (/api/*)
  2. Single-Page Application (SPA) static asset serving and client-side routing
  3. Automatic database connectivity check and schema migration verification
  4. Process lifecycle management and PID tracking
================================================================================
"""

import atexit
import os
import signal
import sys
import time
from pathlib import Path

# Ensure root directory is in Python module search path
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

PID_FILE = BASE_DIR / "shiftlog.pid"


def is_process_running(pid: int) -> bool:
    """Checks whether a process with the given PID is actively running."""
    if pid <= 0:
        return False
    if sys.platform == "win32":
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            SYNCHRONIZE = 0x00100000
            process = kernel32.OpenProcess(SYNCHRONIZE, False, pid)
            if process:
                kernel32.CloseHandle(process)
                return True
            return False
        except Exception:
            return False
    else:
        try:
            os.kill(pid, 0)
            return True
        except (OSError, ProcessLookupError):
            return False


def setup_pid_file() -> None:
    """Manages the PID file to prevent multiple conflicting application instances."""
    if PID_FILE.exists():
        try:
            with open(PID_FILE, "r") as f:
                old_pid = int(f.read().strip())
            if is_process_running(old_pid):
                print(f"[ERROR] An instance of ShiftLog is already running with PID {old_pid}.")
                print(f"        If this is incorrect, stop that process or remove: {PID_FILE}")
                sys.exit(1)
            else:
                # Stale PID file
                PID_FILE.unlink(missing_ok=True)
        except Exception:
            PID_FILE.unlink(missing_ok=True)

    current_pid = os.getpid()
    with open(PID_FILE, "w") as f:
        f.write(str(current_pid))

    def cleanup_pid():
        if PID_FILE.exists():
            try:
                PID_FILE.unlink(missing_ok=True)
            except Exception:
                pass

    atexit.register(cleanup_pid)


def handle_shutdown_signals():
    """Registers graceful signal handlers for termination signals."""
    def signal_handler(signum, frame):
        sig_name = signal.Signals(signum).name
        print(f"\n[INFO] Received {sig_name}. Shutting down ShiftLog Pro gracefully...")
        if PID_FILE.exists():
            PID_FILE.unlink(missing_ok=True)
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, signal_handler)


def preflight_checks(settings):
    """Verifies environment, database connectivity, and frontend bundle."""
    print("=" * 78)
    print("  BOSCH SHIFT LOGBOOK MANAGEMENT SYSTEM (ShiftLog Pro)")
    print("  Industrial Shift Task, Target & Handover Management")
    print("=" * 78)
    print(f"  * Environment:       {settings.ENVIRONMENT}")
    print(f"  * Host Binding:      {settings.HOST}")
    print(f"  * External Port:     {settings.PORT}")
    print(f"  * Timezone:          {settings.APP_TIMEZONE}")
    print(f"  * Python Version:    {sys.version.split()[0]} ({sys.platform})")
    print(f"  * Process ID (PID):  {os.getpid()}")
    print("-" * 78)

    # 1. Check frontend assets
    frontend_dist = BASE_DIR / "frontend" / "dist"
    index_html = frontend_dist / "index.html"
    if index_html.is_file():
        print(f"  [OK] Frontend assets verified ({frontend_dist})")
    else:
        print(f"  [WARNING] Frontend bundle not found at {index_html}")
        print("            Run 'npm run build' inside frontend/ to build production UI.")

    # 2. Check Database Connectivity
    from backend.app.database.connection import get_db_connection, get_effective_db_port
    from backend.app.database.init_db import init_database

    effective_port = get_effective_db_port()
    print(f"  [*] Connecting to MariaDB on {settings.DB_HOST}:{effective_port} (DB: {settings.DB_NAME})...")

    db_ready = False
    for attempt in range(1, 4):
        try:
            with get_db_connection() as conn:
                res = conn.execute("SELECT 1 as test;")
                row = res.fetchone()
                if row:
                    print(f"  [OK] Database connection verified on attempt {attempt}.")
                    db_ready = True
                    break
        except Exception as e:
            if attempt < 3:
                print(f"  [WAIT] Database check attempt {attempt} failed ({e}). Retrying in 2s...")
                time.sleep(2)
            else:
                print(f"  [WARNING] Database unreachable: {e}")
                print(f"            Please ensure MariaDB is running on {settings.DB_HOST}:{settings.DB_PORT}")
                print("            and that credentials in .env are correct.")

    if db_ready:
        try:
            print("  [*] Verifying and applying database schema and seed data...")
            init_database()
            print("  [OK] Database schema up-to-date.")
        except Exception as e:
            print(f"  [WARNING] Schema verification warning: {e}")

    print("=" * 78)
    print(f"  Application URL:     http://{settings.HOST if settings.HOST != '0.0.0.0' else '10.168.159.236'}:{settings.PORT}/login")
    print(f"  Local Access:        http://127.0.0.1:{settings.PORT}/login")
    print(f"  API Health Endpoint: http://127.0.0.1:{settings.PORT}/api/health")
    print("=" * 78)
    print("  Application running. Press Ctrl+C to stop.\n")


def main():
    setup_pid_file()
    handle_shutdown_signals()

    # Import settings after setup
    from backend.app.config import settings
    preflight_checks(settings)

    import uvicorn
    uvicorn.run(
        "backend.app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        log_level="info",
        access_log=True,
        proxy_headers=True,
        forwarded_allow_ips="*",
    )


if __name__ == "__main__":
    main()
