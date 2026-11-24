# 📘 MariaDB Remote Connection Guide
### Connect Your Windows 11 Laptop to MariaDB on Red Hat Linux VM
**Project:** ShiftLog Pro | **Target Database:** MariaDB 13.0.2 / 10.11+ | **Storage:** InnoDB (utf8mb4)

---

## ⚡ Quick Navigation

- [1. At a Glance: Architecture & Rules](#1-at-a-glance-architecture--rules)
- [2. Quick Action Checklist: Your 6 Values](#2-quick-action-checklist-your-6-values)
- [3. How to Find Each Value (Step-by-Step)](#3-how-to-find-each-value-step-by-step)
  - [A. Find the Linux VM IP Address (`DB_HOST`)](#a-find-the-linux-vm-ip-address-db_host)
  - [B. Find the MariaDB Port (`DB_PORT`)](#b-find-the-mariadb-port-db_port)
  - [C. Find the MariaDB Bind Address (Network Interface)](#c-find-the-mariadb-bind-address-network-interface)
  - [D. Verify the Database Name (`DB_NAME`)](#d-verify-the-database-name-db_name)
  - [E. Verify the Application Username (`DB_USER`)](#e-verify-the-application-username-db_user)
  - [F. Obtain the Database Password Securely (`DB_PASSWORD`)](#f-obtain-the-database-password-securely-db_password)
- [4. For Your DBA: Remote User Provisioning](#4-for-your-dba-remote-user-provisioning)
- [5. Network & Firewall Requirements](#5-network--firewall-requirements)
- [6. Test the Connection from Windows (PowerShell)](#6-test-the-connection-from-windows-powershell)
- [7. Configure Your Backend (`backend/.env`)](#7-configure-your-backend-backendenv)
- [8. Complete Startup Procedure (11 Steps)](#8-complete-startup-procedure-11-steps)
- [9. Safe Database Verification Commands](#9-safe-database-verification-commands)
- [10. Troubleshooting Guide](#10-troubleshooting-guide)
- [11. Mandatory Security Rules](#11-mandatory-security-rules)

---

## 1. At a Glance: Architecture & Rules

```text
========================================================================================
  YOUR WINDOWS 11 LAPTOP                                     RED HAT LINUX VM
========================================================================================
  [ Web Browser ]                                            [ MariaDB Server ]
         │ (http://localhost:5173)                                  │
         ▼                                                          │
  [ React + Vite UI ]                                               │
         │ (REST API / JSON)                                        │
         ▼                                                          │
  [ Python FastAPI Backend ] ──(Encrypted TCP Network)─────────────►│ Port 3306 (InnoDB)
    (Uvicorn on port 8000)                                     (Database: shift_logbook)
========================================================================================
```

### Three Golden Rules to Remember:
1. **React Never Touches MariaDB**: Your browser only talks to Python (`http://127.0.0.1:8000`). Python alone connects across the network to MariaDB on the VM.
2. **Never Use `root`**: The Python backend connects using the application user `shift_app`.
3. **Keep the Database Private**: MariaDB must remain on your corporate private network or VPN. It must never be exposed to the public internet.

---

## 2. Quick Action Checklist: Your 6 Values

Before running the application, you need to collect these 6 values to put into your `backend/.env` file:

```text
┌──────────────┬─────────────────────────────┬───────────────────────────┬──────────────────────┐
│ Variable     │ Meaning                     │ How to Find It            │ Example Value        │
├──────────────┼─────────────────────────────┼───────────────────────────┼──────────────────────┤
│ DB_HOST      │ Linux VM IP address         │ Run 'hostname -I' in VM   │ 10.20.30.45          │
│ DB_PORT      │ MariaDB listening port      │ Run 'SELECT @@port;'      │ 3306                 │
│ DB_NAME      │ Database name               │ Run 'SHOW DATABASES;'     │ shift_logbook        │
│ DB_USER      │ Application username        │ Pre-defined account       │ shift_app            │
│ DB_PASSWORD  │ Secure user password        │ Provided by your DBA      │ Provided securely    │
│ DB_CHARSET   │ Character encoding          │ Pre-configured standard   │ utf8mb4              │
└──────────────┴─────────────────────────────┴───────────────────────────┴──────────────────────┘
```

---

## 3. How to Find Each Value (Step-by-Step)

---

### A. Find the Linux VM IP Address (`DB_HOST`)

> **Where to run this:** Inside your **PuTTY terminal** connected to the Red Hat Linux VM.

#### Step A.1: Log in via PuTTY
1. Open **PuTTY** on your Windows laptop.
2. Enter the VM Host Name or temporary IP provided by your IT department (Port `22`).
3. Click **Open** and sign in with your corporate Linux username and password.

#### Step A.2: Run IP discovery commands
Run this command in the PuTTY terminal:

```bash
# [PuTTY - Linux VM]
hostname -I
```

#### What you will see:
```text
10.20.30.45 192.168.122.1
```

#### Step A.3: Select the correct IP:
- ✅ **Use the first corporate private IP** (e.g., `10.20.30.45`).
- ❌ **Do NOT use `127.0.0.1`** (this is localhost, only refers to the VM itself).
- ❌ **Do NOT use `192.168.122.1` or virtual bridge IPs** (these are internal VM interfaces).

> [!TIP]
> **Check with IT**: If your VM displays multiple network IPs, ask your IT team: *"Which IP address should client laptops use to reach this VM?"*

---

### B. Find the MariaDB Port (`DB_PORT`)

> **Where to run this:** Inside the **MariaDB prompt** on your Linux VM.

Never assume the port is 3306. Secondary or hardened installations often use other ports (like 3300).

#### Step B.1: Log into MariaDB on the VM
In your PuTTY terminal, run:

```bash
# [PuTTY - Linux VM]
sudo mariadb -u root -p
```
*(Enter your MariaDB root password when prompted)*

#### Step B.2: Query the active listening port
At the `MariaDB [(none)]>` prompt, type:

```sql
-- [MariaDB Prompt]
SELECT @@port;
```

#### Expected output:
```text
+--------+
| @@port |
+--------+
|   3306 |
+--------+
```

- If it says `3306`, your `DB_PORT` is `3306`.
- If it says `3300`, your `DB_PORT` is `3300`. Record this number.

---

### C. Find the MariaDB Bind Address (Network Interface)

> **Where to run this:** Inside the **MariaDB prompt** on your Linux VM.

By default, MariaDB often listens *only* to programs running inside the VM (`127.0.0.1`). If so, your Windows laptop will be blocked.

#### Check the bind address:
```sql
-- [MariaDB Prompt]
SHOW VARIABLES LIKE 'bind_address';
```

#### How to read the result:
| Result Value | What it Means | Can Windows Laptop Connect? |
|---|---|:---:|
| `127.0.0.1` | Local-only. Listens only inside the VM. | ❌ **NO** (Connection Refused) |
| `10.20.30.45` | Listens specifically on the corporate network card. | ✅ **YES** |
| `0.0.0.0` | Listens on all network cards. | ✅ **YES** |

> [!IMPORTANT]
> **If bind_address is `127.0.0.1`:**  
> Your Database Administrator (DBA) or Linux Admin must edit `/etc/my.cnf.d/server.cnf` to set `bind-address = 0.0.0.0` and restart MariaDB (`sudo systemctl restart mariadb`). **Do not change this without DBA approval.**

---

### D. Verify the Database Name (`DB_NAME`)

> **Where to run this:** Inside the **MariaDB prompt** on your Linux VM.

Verify that the application database exists:

```sql
-- [MariaDB Prompt]
SHOW DATABASES;
```

#### Expected output:
```text
+--------------------+
| Database           |
+--------------------+
| information_schema |
| mysql              |
| performance_schema |
| shift_logbook      |
+--------------------+
```

Verify you can switch into it:
```sql
-- [MariaDB Prompt]
USE shift_logbook;
SELECT DATABASE();
```
- Your `DB_NAME` is **`shift_logbook`**.

---

### E. Verify the Application Username (`DB_USER`)

> **Where to run this:** Inside the **MariaDB prompt** on your Linux VM.

Verify the `shift_app` account and which hosts it is allowed to connect from:

```sql
-- [MariaDB Prompt]
SELECT User, Host FROM mysql.user WHERE User = 'shift_app';
```

#### Understanding the `Host` column:
- `'shift_app'@'localhost'` or `'127.0.0.1'` → Can **only** connect from inside the VM.
- `'shift_app'@'10.20.15.72'` → Can connect **specifically from your laptop IP**. *(Best security practice).*
- `'shift_app'@'10.20.%.%'` → Can connect from any workstation in your corporate subnet.
- `'shift_app'@'%'` → Can connect from any IP. *(Permissible in dev, discouraged in prod).*

> [!CAUTION]
> **Why we never use `root`**: The `root` account has permission to delete entire databases and shut down the server. The application must only use `shift_app`.

---

### F. Obtain the Database Password Securely (`DB_PASSWORD`)

- Your Database Administrator (DBA) must generate and provide the password securely.
- **Safety Rules**:
  - Never send or ask for passwords in unencrypted chat (Teams, Slack) or email.
  - Never put passwords in screenshots or README files.
  - Never commit your `.env` file to Git.
  - Keep the password strictly inside your personal `backend/.env` file.

---

## 4. For Your DBA: Remote User Provisioning

> [!NOTE]
> **Share this section with your Database Administrator (DBA).**  
> Developers do not run these commands without authorization.

The DBA provisions least-privilege remote access for your laptop:

```sql
-- [MariaDB Prompt - DBA ONLY]

-- 1. Create dedicated user restricted to your laptop IP (e.g., 10.20.15.72)
CREATE USER IF NOT EXISTS 'shift_app'@'10.20.15.72' 
IDENTIFIED BY '<SECURE_STRONG_PASSWORD>';

-- 2. Grant runtime permissions on shift_logbook only
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, INDEX, ALTER, DROP, TRIGGER 
ON shift_logbook.* 
TO 'shift_app'@'10.20.15.72';

-- 3. Apply changes immediately
FLUSH PRIVILEGES;

-- 4. Verify grants
SHOW GRANTS FOR 'shift_app'@'10.20.15.72';
```

---

## 5. Network & Firewall Requirements

For traffic to reach MariaDB on the Linux VM, the corporate network and VM firewall must allow port 3306.

```text
[ Windows 11 Laptop ] ──(Port 3306)──► [ Corporate Router ] ──► [ RHEL firewalld ] ──► [ MariaDB ]
```

### Linux Admin Firewall Configuration (PuTTY):
```bash
# [PuTTY - Linux VM]

# 1. Allow port 3306 from your specific laptop IP (e.g., 10.20.15.72)
sudo firewall-cmd --permanent --add-rich-rule='rule family="ipv4" source address="10.20.15.72" port port="3306" protocol="tcp" accept'

# 2. Reload firewall to apply
sudo firewall-cmd --reload

# 3. Confirm rule is active
sudo firewall-cmd --list-all
```

> [!CAUTION]
> **Never Disable Firewalls or SELinux**:
> - Never run `sudo systemctl stop firewalld`.
> - Never run `sudo setenforce 0`.
> In corporate enterprise environments, security policies require explicit port allowances, never disabling protection.

---

## 6. Test the Connection from Windows (PowerShell)

Perform these two quick verification tests from your Windows 11 laptop before running the app.

---

### Test 1: Test Network Reachability
Open **Windows PowerShell** on your laptop and run:

```powershell
# [Windows PowerShell]
Test-NetConnection -ComputerName <VM_PRIVATE_IP> -Port 3306
```
*(Replace `<VM_PRIVATE_IP>` with your actual VM IP, e.g. `10.20.30.45`)*

#### Expected Success Output:
```powershell
ComputerName     : 10.20.30.45
RemoteAddress    : 10.20.30.45
RemotePort       : 3306
TcpTestSucceeded : True
```

- ✅ If `TcpTestSucceeded : True` → The network path is open! Proceed to Test 2.
- ❌ If `TcpTestSucceeded : False` → Network or firewall is blocking port 3306. Check Section 10 (Troubleshooting).

---

### Test 2: Test MariaDB Login
In **Windows PowerShell**, test logging in directly:

```powershell
# [Windows PowerShell]
mariadb -h <VM_PRIVATE_IP> -P 3306 --protocol=TCP -u shift_app -p shift_logbook
```
*(Enter your `shift_app` password when prompted)*

#### Once connected, run this quick check:
```sql
-- [MariaDB Prompt]
SELECT USER(), CURRENT_USER(), DATABASE(), @@port;
```

#### Expected output:
```text
+-----------------------+-----------------------+---------------+--------+
| USER()                | CURRENT_USER()        | DATABASE()    | @@port |
+-----------------------+-----------------------+---------------+--------+
| shift_app@10.20.15.72 | shift_app@10.20.15.72 | shift_logbook |   3306 |
+-----------------------+-----------------------+---------------+--------+
```

Type `EXIT;` to return to PowerShell. Your database connection is 100% verified!

---

## 7. Configure Your Backend (`backend/.env`)

Now configure your local Python backend to talk to the remote VM.

### Location of File:
```text
Shift_log_V1\backend\.env
```

### Edit `backend\.env` with your values:
Open `backend\.env` in Notepad or VS Code and set the `DB_*` lines:

```ini
# ==============================================================================
# ShiftLog Pro - Remote MariaDB Configuration
# ==============================================================================

ENVIRONMENT=development
HOST=127.0.0.1
PORT=8000
DEBUG=false
APP_TIMEZONE=UTC

# ------------------------------------------------------------------------------
# Remote MariaDB on Red Hat VM
# ------------------------------------------------------------------------------
DB_HOST=10.20.30.45
DB_PORT=3306
DB_NAME=shift_logbook
DB_USER=shift_app
DB_PASSWORD=YourSecurePasswordHere!
DB_CHARSET=utf8mb4

# ------------------------------------------------------------------------------
# Connection Pool (SQLAlchemy QueuePool)
# ------------------------------------------------------------------------------
DB_POOL_SIZE=5
DB_MAX_OVERFLOW=5
DB_POOL_TIMEOUT=30
DB_POOL_RECYCLE=1800

# ------------------------------------------------------------------------------
# Security & Sessions
# ------------------------------------------------------------------------------
SECRET_KEY=dev-insecure-secret-key-change-in-production-only-for-tests-32chars
SESSION_COOKIE_NAME=shift_session_id
SESSION_MAX_AGE_SECONDS=43200
SESSION_SECURE_COOKIE=false
SESSION_SAME_SITE=lax

# ------------------------------------------------------------------------------
# Rate Limiting & CORS
# ------------------------------------------------------------------------------
LOGIN_RATE_LIMIT_MAX_ATTEMPTS=5
LOGIN_RATE_LIMIT_WINDOW_SECONDS=60
CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

### Verify Configuration (Without Printing Passwords):
Run this in PowerShell:

```powershell
# [Windows PowerShell]
backend\.venv\Scripts\python -c "from backend.app.config import settings; print(f'Connected to: {settings.DB_USER}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}')"
```

#### Expected output:
```text
Connected to: shift_app@10.20.30.45:3306/shift_logbook
```

---

## 8. Complete Startup Procedure (11 Steps)

Follow these steps from start to finish:

| Step | Action | Where to Run | Command |
|:---:|---|---|---|
| **1** | Ping VM | Windows PowerShell | `Test-Connection <VM_IP> -Count 2` |
| **2** | Check MariaDB Status | PuTTY (Linux) | `sudo systemctl is-active mariadb` *(must say 'active')* |
| **3** | Check Database Exists | PuTTY (MariaDB) | `SHOW DATABASES;` |
| **4** | Check User Permissions | PuTTY (MariaDB) | `SHOW GRANTS FOR 'shift_app'@'<LAPTOP_IP>';` |
| **5** | Test Network Port | Windows PowerShell | `Test-NetConnection <VM_IP> -Port 3306` |
| **6** | Update `.env` | Windows Editor | Save VM IP, port, and password into `backend\.env` |
| **7** | Activate Python Virtualenv | Windows PowerShell | `.\backend\.venv\Scripts\Activate.ps1` |
| **8** | Start Backend Server | Windows PowerShell (T1) | `uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload` |
| **9** | Start Frontend Server | Windows PowerShell (T2) | `cd frontend ; npm run dev` |
| **10** | Open Web Browser | Browser | Navigate to `http://localhost:5173` |
| **11** | Log In & Test | Browser | Sign in with `admin` or `supervisor1` |

---

## 9. Safe Database Verification Commands

To inspect the remote database without altering data, use these safe read-only SQL queries:

```sql
-- [MariaDB Prompt]

-- 1. List all 9 application tables
SHOW FULL TABLES WHERE Table_type = 'BASE TABLE';

-- 2. Inspect table structure of shift_logs
DESCRIBE shift_logs;

-- 3. Check total users count
SELECT COUNT(*) AS total_users FROM users;

-- 4. Check active departments
SELECT id, code, name, is_active FROM departments;

-- 5. Check foreign key relationships
SELECT CONSTRAINT_NAME, COLUMN_NAME, REFERENCED_TABLE_NAME 
FROM information_schema.KEY_COLUMN_USAGE 
WHERE TABLE_SCHEMA = 'shift_logbook' AND REFERENCED_TABLE_NAME IS NOT NULL;

-- 6. Check audit log immutability triggers
SHOW TRIGGERS WHERE `Table` = 'audit_logs';
```

---

## 10. Troubleshooting Guide

When something goes wrong, look up the symptom below:

```text
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ PROBLEM: "Connection refused"                                                          │
├────────────────────────────────────────────────────────────────────────────────────────┤
│ Cause:    MariaDB is stopped, or bind-address is set to 127.0.0.1 (local only).        │
│ Check:    In PuTTY run: sudo systemctl status mariadb                                  │
│ Fix:      1. Start service: sudo systemctl start mariadb                               │
│           2. Ask DBA to set 'bind-address = 0.0.0.0' in /etc/my.cnf.d/server.cnf       │
│ Owner:    IT / DBA Action                                                              │
└────────────────────────────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────────────────────────────┐
│ PROBLEM: "Connection timed out"                                                        │
├────────────────────────────────────────────────────────────────────────────────────────┤
│ Cause:    RHEL firewall (firewalld) or corporate router is blocking port 3306.         │
│ Check:    In PowerShell: Test-NetConnection <VM_IP> -Port 3306                         │
│ Fix:      In PuTTY: sudo firewall-cmd --permanent --add-port=3306/tcp                 │
│                     sudo firewall-cmd --reload                                         │
│ Owner:    Linux Admin Action                                                           │
└────────────────────────────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────────────────────────────┐
│ PROBLEM: "Access denied for user 'shift_app'"                                          │
├────────────────────────────────────────────────────────────────────────────────────────┤
│ Cause:    Incorrect password in backend/.env or typo in username.                      │
│ Check:    Inspect DB_PASSWORD in backend/.env                                          │
│ Fix:      Re-enter the exact password provided by your DBA.                            │
│ Owner:    Developer Action                                                             │
└────────────────────────────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────────────────────────────┐
│ PROBLEM: "Host '10.20.15.72' is not allowed to connect"                                │
├────────────────────────────────────────────────────────────────────────────────────────┤
│ Cause:    User exists, but MariaDB grant does not include your laptop's current IP.    │
│ Check:    Run: SELECT User, Host FROM mysql.user WHERE User='shift_app';               │
│ Fix:      Ask DBA to grant access to your IP:                                          │
│           CREATE USER 'shift_app'@'<YOUR_IP>' IDENTIFIED BY '...';                     │
│           GRANT SELECT, INSERT, UPDATE, DELETE ON shift_logbook.* TO 'shift_app'@'...';│
│ Owner:    DBA Action                                                                   │
└────────────────────────────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────────────────────────────┐
│ PROBLEM: "Unknown database 'shift_logbook'"                                            │
├────────────────────────────────────────────────────────────────────────────────────────┤
│ Cause:    The database hasn't been created on the VM yet.                              │
│ Check:    In PuTTY: SHOW DATABASES;                                                    │
│ Fix:      In PuTTY: CREATE DATABASE shift_logbook CHARACTER SET utf8mb4;              │
│           mariadb -u shift_app -p shift_logbook < database/mariadb_schema.sql          │
│ Owner:    DBA / Developer Action                                                       │
└────────────────────────────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────────────────────────────┐
│ PROBLEM: "Wrong port / Cannot connect to 3306"                                         │
├────────────────────────────────────────────────────────────────────────────────────────┤
│ Cause:    MariaDB was configured to listen on a non-standard port (like 3300).         │
│ Check:    In PuTTY MariaDB run: SELECT @@port;                                         │
│ Fix:      Update DB_PORT in backend/.env to match the exact port returned.             │
│ Owner:    Developer Action                                                             │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 11. Mandatory Security Rules

Adhere strictly to these 11 corporate security rules:

1. **Never use `root` in the application**: Always connect as `shift_app`.
2. **Never expose MariaDB publicly**: Only connect over private corporate network or VPN.
3. **Restrict account to source IP**: Ask DBA to tie `shift_app` to your laptop IP or corporate subnet, never `'%'`.
4. **Least-privilege permissions**: Application only needs `SELECT, INSERT, UPDATE, DELETE`.
5. **Keep credentials local**: Passwords reside solely in `backend/.env`. Never commit `.env` to Git.
6. **Zero credentials in frontend**: React code must never contain database hostnames, ports, or passwords.
7. **Never disable SELinux or firewalld**: Always open specific ports rather than turning off security tools.
8. **Enforce SSL/TLS when required**: Use corporate CA certificate verification across external subnets.
9. **Never share passwords**: Never share database passwords over Teams, Slack, email, or tickets.
10. **Use parameterized queries**: The Python backend uses SQLAlchemy parameter binding to stop SQL injection.
11. **Respect audit immutability**: Do not attempt to disable triggers protecting `audit_logs`.
