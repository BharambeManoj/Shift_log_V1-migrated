# ShiftLog Pro — Linux VM Deployment & Quick-Start Guide

> **Target Server**: `chkvm00048.apac.bosch.com` (`10.168.159.236`)  
> **Linux User**: `rbadmin_app1`  
> **Application Directory**: `/opt/shiftlog`  
> **External Application URL**: `http://10.168.159.236:8443/login`  
> **Single Startup Command**: `python run.py`  
> **Network Mode**: Offline / Air-Gapped Corporate Network  

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [Prerequisites & VM Verification](#2-prerequisites--vm-verification)
3. [Transferring Files via WinSCP](#3-transferring-files-via-winscp)
4. [Python Virtual Environment Setup (100% Offline)](#4-python-virtual-environment-setup-100-offline)
5. [MariaDB Database Setup & Initialization](#5-mariadb-database-setup--initialization)
6. [Configuring Environment Variables (`.env`) with `nano`](#6-configuring-environment-variables-env-with-nano)
7. [Single-File Application Startup (`python run.py`)](#7-single-file-application-startup-python-runpy)
8. [Configuring systemd Service (`shiftlog.service`)](#8-configuring-systemd-service-shiftlogservice)
9. [Firewall & Port Configuration](#9-firewall--port-configuration)
10. [Troubleshooting Guide](#10-troubleshooting-guide)
11. [Database Backup & Recovery](#11-database-backup--recovery)

---

## 1. Architecture Overview

ShiftLog Pro is unified into a **single-process, single-port application**:

```
Client Web Browser (Desktop / Laptop)
            │
            │ HTTP (Port 8443)
            ▼
┌─────────────────────────────────────────────────────────────┐
│ Linux VM (10.168.159.236)                                   │
│                                                             │
│   /opt/shiftlog/run.py (Single Unified Process)             │
│   ┌─────────────────────────────────────────────────────┐   │
│   │ Uvicorn ASGI Server (Listening on 0.0.0.0:8443)     │   │
│   │                                                     │   │
│   │ ├── /api/*          ──> FastAPI REST API Endpoints   │   │
│   │ ├── /assets/*       ──> Built React Vite Assets     │   │
│   │ └── /* (SPA Fallback) -> frontend/dist/index.html   │   │
│   └─────────────────────────────────────────────────────┘   │
│                              │                              │
│                              ▼ SQL (Port 3306)              │
│   ┌─────────────────────────────────────────────────────┐   │
│   │ MariaDB Database (shift_logbook)                    │   │
│   └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

- **Single External Port**: Port `8443` serves both the React Single-Page Application and the FastAPI API.
- **No Node.js/npm Required on VM**: The frontend is pre-compiled into `frontend/dist`.
- **Zero Internet Requirement**: All Python packages are pre-packaged as Linux x86_64 wheels in `wheels/`.

---

## 2. Prerequisites & VM Verification

Connect to the VM via **PuTTY** using SSH:
- **Host**: `10.168.159.236` (or `chkvm00048.apac.bosch.com`)
- **Port**: `22`
- **Username**: `rbadmin_app1`

Run the following commands to verify system requirements:

```bash
# 1. Verify Linux OS version (RHEL 8/9, CentOS, or Debian/Ubuntu)
cat /etc/os-release

# 2. Verify Python version (Python 3.10, 3.11, or 3.12 recommended)
python3 --version

# 3. Verify MariaDB is installed and running
sudo systemctl status mariadb
# (If not running, start it: sudo systemctl enable --now mariadb)

# 4. Verify MariaDB client CLI is available
mariadb --version || mysql --version

# 5. Verify target application directory exists and has correct ownership
sudo mkdir -p /opt/shiftlog
sudo chown -R rbadmin_app1:rbadmin_app1 /opt/shiftlog
```

---

## 3. Transferring Files via WinSCP

1. Open **WinSCP** on your Windows laptop.
2. Configure the connection:
   - **File protocol**: SFTP
   - **Host name**: `10.168.159.236`
   - **Port number**: `22`
   - **User name**: `rbadmin_app1`
   - **Password**: Your VM password
3. In the right pane (remote VM), navigate to `/opt/shiftlog`.
4. In the left pane (local PC), navigate to the folder containing `shiftlog_deployment.zip`.
5. Drag and drop `shiftlog_deployment.zip` into `/opt/shiftlog`.
6. Switch to your **PuTTY** session and extract the archive:

```bash
cd /opt/shiftlog

# Unzip deployment archive
unzip -o shiftlog_deployment.zip

# Ensure rbadmin_app1 owns all extracted files
sudo chown -R rbadmin_app1:rbadmin_app1 /opt/shiftlog
chmod +x run.py install_linux.sh
```

---

## 4. Python Virtual Environment Setup (100% Offline)

We provide a 1-click installer `install_linux.sh` which creates the virtual environment and installs all dependencies from the local `wheels/` directory without connecting to the internet.

Run:

```bash
cd /opt/shiftlog
bash install_linux.sh
```

### Manual Steps (Alternative):

If you prefer to run the commands manually:

```bash
cd /opt/shiftlog

# 1. Create Python virtual environment
python3 -m venv .venv

# 2. Activate virtual environment
source .venv/bin/activate

# 3. Install packages offline from the wheels folder
pip install --no-index --find-links=wheels -r backend/requirements.txt
```

Verification:
```bash
python -c "import fastapi, uvicorn, pydantic, sqlalchemy, pymysql, argon2; print('All core modules imported successfully!')"
```

---

## 5. MariaDB Database Setup & Initialization

Log in to MariaDB as `root` (or administrative user) to create the database, user, and apply permissions:

```bash
sudo mysql -u root -p
```

Inside the MariaDB shell, run the following SQL commands:

```sql
-- 1. Create Shift Logbook database with utf8mb4 encoding
CREATE DATABASE IF NOT EXISTS shift_logbook
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

-- 2. Create the application user with a secure password
CREATE USER IF NOT EXISTS 'shift_app'@'localhost' IDENTIFIED BY 'ShiftApp@2026Secure!';
CREATE USER IF NOT EXISTS 'shift_app'@'127.0.0.1' IDENTIFIED BY 'ShiftApp@2026Secure!';

-- 3. Grant privileges on shift_logbook database
GRANT ALL PRIVILEGES ON shift_logbook.* TO 'shift_app'@'localhost';
GRANT ALL PRIVILEGES ON shift_logbook.* TO 'shift_app'@'127.0.0.1';

-- 4. Flush privileges and exit
FLUSH PRIVILEGES;
EXIT;
```

### Import Initial Schema:

```bash
mysql -u shift_app -p'ShiftApp@2026Secure!' shift_logbook < /opt/shiftlog/database/mariadb_schema.sql
```

> **Note**: Even if you skip manual import, `python run.py` automatically checks and initializes the schema on startup!

---

## 6. Configuring Environment Variables (`.env`) with `nano`

The transfer package includes a production `.env` at `/opt/shiftlog/.env`. Open it with `nano`:

```bash
nano /opt/shiftlog/.env
```

Review and adjust the configuration:

```ini
# ==============================================================================
# ShiftLog Pro - Production Environment Configuration
# ==============================================================================
APP_ENV=production
ENVIRONMENT=production
DEBUG=false
HOST=0.0.0.0
PORT=8443
APP_TIMEZONE=Asia/Kolkata

# MariaDB Connection Settings
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=shift_logbook
DB_USER=shift_app
DB_PASSWORD=ShiftApp@2026Secure!
DB_CHARSET=utf8mb4

# Database Connection Pool Settings
DB_POOL_SIZE=10
DB_MAX_OVERFLOW=10
DB_POOL_TIMEOUT=30
DB_POOL_RECYCLE=1800

# Security & Session Settings
SECRET_KEY=c8f8b89e3a7b451296a8435d0382f7e1b5c942da01837e2964e7c3b90a5d2e1f
SESSION_COOKIE_NAME=shift_session_id
SESSION_MAX_AGE_SECONDS=43200
SESSION_SECURE_COOKIE=false
SESSION_SAME_SITE=lax

# Rate Limiting
LOGIN_RATE_LIMIT_MAX_ATTEMPTS=5
LOGIN_RATE_LIMIT_WINDOW_SECONDS=60

# Allowed CORS Origins
CORS_ALLOWED_ORIGINS=http://10.168.159.236:8443,http://localhost:8443,http://127.0.0.1:8443
```

To save and exit in `nano`:
- Press `Ctrl + O`, then press `Enter` (Write Out).
- Press `Ctrl + X` (Exit).

---

## 7. Single-File Application Startup (`python run.py`)

To start the application manually:

```bash
cd /opt/shiftlog
source .venv/bin/activate
python run.py
```

### Expected Startup Output:

```
==============================================================================
  BOSCH SHIFT LOGBOOK MANAGEMENT SYSTEM (ShiftLog Pro)
  Industrial Shift Task, Target & Handover Management
==============================================================================
  * Environment:       production
  * Host Binding:      0.0.0.0
  * External Port:     8443
  * Timezone:          Asia/Kolkata
  * Python Version:    3.12.x (linux)
  * Process ID (PID):  12345
------------------------------------------------------------------------------
  [OK] Frontend assets verified (/opt/shiftlog/frontend/dist)
  [*] Connecting to MariaDB on 127.0.0.1:3306 (DB: shift_logbook)...
  [OK] Database connection verified on attempt 1.
  [*] Verifying and applying database schema and seed data...
  [OK] Database schema up-to-date.
==============================================================================
  Application URL:     http://10.168.159.236:8443/login
  Local Access:        http://127.0.0.1:8443/login
  API Health Endpoint: http://127.0.0.1:8443/api/health
==============================================================================
  Application running. Press Ctrl+C to stop.

INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8443 (Press CTRL+C to quit)
```

### Test from PuTTY Terminal:

Open another terminal or press `Ctrl+Z` / background:

```bash
# 1. Test API health
curl -s http://127.0.0.1:8443/api/health

# Expected response:
# {"status":"online","service":"shift-logbook-api","version":"1.0.0","database":"healthy","environment":"production"}

# 2. Test SPA frontend
curl -s http://127.0.0.1:8443/login | head -n 5
# Returns HTML with <title>ShiftLog Pro ...</title>
```

### Access from Client Browser:
Open your web browser on your corporate laptop and visit:
👉 **`http://10.168.159.236:8443/login`**

---

## 8. Configuring systemd Service (`shiftlog.service`)

To run ShiftLog Pro automatically in the background as a Linux system service that restarts on reboot:

```bash
# 1. Copy service unit file to systemd directory
sudo cp /opt/shiftlog/deployment/shiftlog.service /etc/systemd/system/

# 2. Reload systemd daemon
sudo systemctl daemon-reload

# 3. Enable service to start on system boot
sudo systemctl enable shiftlog

# 4. Start the service immediately
sudo systemctl start shiftlog

# 5. Check service status
sudo systemctl status shiftlog
```

### Useful Service Commands:

| Action | Command |
|---|---|
| Check Status | `sudo systemctl status shiftlog` |
| View Live Logs | `journalctl -u shiftlog -f` |
| View Last 100 Logs | `journalctl -u shiftlog -n 100 --no-pager` |
| Restart Service | `sudo systemctl restart shiftlog` |
| Stop Service | `sudo systemctl stop shiftlog` |

---

## 9. Firewall & Port Configuration

If users on the corporate network cannot open `http://10.168.159.236:8443/login`, allow port `8443` in the Linux firewall (`firewalld` on RHEL/CentOS):

```bash
# Check firewall status
sudo firewall-cmd --state

# Open TCP port 8443 permanently
sudo firewall-cmd --zone=public --add-port=8443/tcp --permanent

# Reload firewall rules
sudo firewall-cmd --reload

# Verify port is open
sudo firewall-cmd --list-ports | grep 8443
```

*(On Ubuntu/Debian using UFW)*:
```bash
sudo ufw allow 8443/tcp
sudo ufw status
```

---

## 10. Troubleshooting Guide

### Issue A: "Access denied for user 'shift_app'@'localhost'"
- **Cause**: MariaDB password mismatch between `/opt/shiftlog/.env` and the SQL `CREATE USER` command.
- **Fix**: Reset user password in MariaDB:
  ```bash
  sudo mysql -u root -p
  ALTER USER 'shift_app'@'localhost' IDENTIFIED BY 'ShiftApp@2026Secure!';
  ALTER USER 'shift_app'@'127.0.0.1' IDENTIFIED BY 'ShiftApp@2026Secure!';
  FLUSH PRIVILEGES;
  EXIT;
  ```

### Issue B: "[Errno 98] Address already in use: ('0.0.0.0', 8443)"
- **Cause**: A previous process is still holding port 8443 or another service is bound to it.
- **Fix**:
  ```bash
  sudo ss -tulpn | grep 8443
  # Kill the offending process by PID:
  sudo kill -9 <PID>
  rm -f /opt/shiftlog/shiftlog.pid
  ```

### Issue C: "An instance of ShiftLog is already running with PID XXXX"
- **Cause**: A stale PID file exists after an unexpected system shutdown.
- **Fix**:
  ```bash
  rm -f /opt/shiftlog/shiftlog.pid
  python run.py
  ```

### Issue D: Browser shows "Connection Refused"
- **Cause**: Service is stopped, or port 8443 is blocked by the OS firewall.
- **Fix**:
  1. Check service: `sudo systemctl status shiftlog`
  2. Check listening port: `sudo ss -tlpn | grep 8443`
  3. Check firewall: `sudo firewall-cmd --list-ports`

---

## 11. Database Backup & Recovery

### Automated Database Backup Script:

Create a daily backup script `/opt/shiftlog/scripts/backup_db.sh`:

```bash
#!/bin/bash
BACKUP_DIR="/opt/shiftlog/backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
mkdir -p "$BACKUP_DIR"

mysqldump -u shift_app -p'ShiftApp@2026Secure!' \
  --single-transaction \
  --routines \
  --triggers \
  shift_logbook > "$BACKUP_DIR/shift_logbook_$TIMESTAMP.sql"

# Keep last 30 days
find "$BACKUP_DIR" -type f -name "*.sql" -mtime +30 -delete
echo "[OK] Backup completed: $BACKUP_DIR/shift_logbook_$TIMESTAMP.sql"
```

Make executable:
```bash
chmod +x /opt/shiftlog/scripts/backup_db.sh
```

### Restore from Backup:

```bash
mysql -u shift_app -p'ShiftApp@2026Secure!' shift_logbook < /opt/shiftlog/backups/shift_logbook_20261124_120000.sql
```
