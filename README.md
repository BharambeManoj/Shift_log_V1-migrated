# ShiftLog Pro — Enterprise Shift Logbook Management System

> **A secure, production-ready, full-stack manufacturing handover and shift operations tracking platform built for high-reliability industrial environments.**

---

## 🚀 Linux VM Production Deployment (Single Command)

For deployment on the Linux VM (`chkvm00048.apac.bosch.com` / `10.168.159.236`):

```bash
# 1. Start the entire application (Backend API + React SPA Frontend on port 8443)
python run.py
```

- **Application URL**: `http://10.168.159.236:8443/login`
- **Application Port**: `8443`
- **Database**: MariaDB port `3306` (`shift_logbook`)
- **systemd Service**: `sudo systemctl start shiftlog`
- **Documentation**:
  - 📖 [Linux VM Quick-Start Guide](file:///docs/QUICK_START_GUIDE.md) (Complete step-by-step for zero-knowledge deployment)
  - 📘 [Application User Manual](file:///docs/USER_MANUAL.md) (Detailed supervisor & admin workflows)
  - 🛠️ [Troubleshooting Guide](file:///docs/TROUBLESHOOTING.md) (Common errors & resolutions)
  - 📋 [Deployment Audit Report](file:///DEPLOYMENT_AUDIT_REPORT.md) (Architecture & verification audit)

---

## Table of Contents

- [A. Introduction](#a-introduction)
  - [1. Purpose & Core Value](#1-purpose--core-value)
  - [2. User Roles & Access Hierarchy](#2-user-roles--access-hierarchy)
  - [3. Key Features](#3-key-features)
  - [4. Technology Stack](#4-technology-stack)
  - [5. System Architecture](#5-system-architecture)
- [B. Complete Project Directory Structure](#b-complete-project-directory-structure)
- [C. Prerequisites & System Requirements](#c-prerequisites--system-requirements)
  - [1. Windows Development Environment](#1-windows-development-environment)
  - [2. Red Hat Linux (RHEL 8/9) Environment](#2-red-hat-linux-rhel-89-environment)
  - [3. Corporate IT & DBA Approval Matrix](#3-corporate-it--dba-approval-matrix)
- [D. Offline Air-Gapped Transfer & VM Deployment Guide (Zero-Knowledge, No Internet)](#d-offline-air-gapped-transfer--vm-deployment-guide-zero-knowledge-no-internet)
- [E. MariaDB 13.0.2 Complete Beginner Guide](#e-mariadb-1302-complete-beginner-guide)
  - [1. Fundamental Database Concepts](#1-fundamental-database-concepts)
  - [2. Administrator Commands & User Provisioning](#2-administrator-commands--user-provisioning)
  - [3. MariaDB CLI vs. MySQL Workbench](#3-mariadb-cli-vs-mysql-workbench)
  - [4. Dedicated Interactive PowerShell Shell (`db_shell.py`)](#4-dedicated-interactive-powershell-shell-db_shellpy)
- [F. Environment Configuration (`.env`)](#f-environment-configuration-env)
- [G. Red Hat Linux VM Deployment Guide (Corporate Production)](#g-red-hat-linux-vm-deployment-guide-corporate-production)
- [H. Application Startup and Shutdown Procedures](#h-application-startup-and-shutdown-procedures)
  - [How to Start the Application](#how-to-start-the-application)
  - [How to Stop the Application](#how-to-stop-the-application)
- [I. Database Maintenance & Verification](#i-database-maintenance--verification)
- [J. Comprehensive Troubleshooting Guide](#j-comprehensive-troubleshooting-guide)
- [K. Security Architecture & Compliance](#k-security-architecture--compliance)
- [L. Frequently Asked Questions (FAQ)](#l-frequently-asked-questions-faq)

---

## A. Introduction

### 1. Purpose & Core Value
In 24/7 manufacturing plants, utility facilities, and continuous production environments, shift handover is the single most critical point of failure. Unclear handoffs, lost communications, and unassigned pending tasks cause equipment downtime, safety hazards, and product quality deviations.

**ShiftLog Pro** solves this by establishing an immutable, audited, and strictly validated digital logbook. It enforces formal shift handovers between incoming and outgoing supervisors, tracks targets achieved versus unachieved, and guarantees complete accountability across every operating department.

### 2. User Roles & Access Hierarchy
ShiftLog Pro enforces strict Role-Based Access Control (RBAC):

1. **System Administrator (`admin`)**:
   - Manages manufacturing departments (Assembly, Machining, Packaging, QA, Maintenance).
   - Provisions, edits, activates, and deactivates supervisor accounts.
   - Views plant-wide statistics, aggregated shift metrics, and audit event streams.
   - Posts official administrative guidance and reviews on shift log entries.
   - Accesses audit logs for compliance reviews.
2. **Shift Supervisor (`supervisor`)**:
   - Creates structured shift logs for assigned operating departments and shift rotations (First, Second, Third shift).
   - Records discrete operational tasks and targets.
   - Enforces the **Two-Stage Outcome Rule**:
     - When an outcome is marked `achieved`, the log is completed normally.
     - When an outcome is marked `not_achieved`, the system mandatorily requires `reason_not_achieved`, `responsible_person`, and `next_shift_instructions`.
   - Flags unachieved shifts for incoming supervisor handover (`pending` status).
   - Reviews and acknowledges incoming pending handovers with digital timestamping.
   - Strictly isolated: Supervisors cannot access administrative configuration or tamper with logs outside their department.

### 3. Key Features
- **Strict Conditional Validation**: Enforces mandatory corrective action fields at both the API level (Pydantic schema) and the database engine level (MariaDB `CHECK` constraints).
- **Formal Handover Acknowledgement**: Incoming supervisors review unresolved tasks from preceding shifts and sign off with digital acknowledgement notes.
- **Append-Only Audit Logging**: All security actions, logins, log creations, status changes, and administrative actions are permanently recorded with IP addresses and before/after state snapshots.
- **Database Immutability Triggers**: MariaDB `BEFORE UPDATE` and `BEFORE DELETE` triggers reject any alteration or removal of audit logs (`SIGNAL SQLSTATE '45000'`).
- **Cryptographic Security**: Passwords hashed with `Argon2id` (the memory-hard winner of the Password Hashing Competition). Session tokens are cryptographically random, stored server-side, and transported exclusively via `HttpOnly`, `SameSite=Lax` cookies.

### 4. Technology Stack
| Layer | Technology | Version | Purpose |
|---|---|---|---|
| **Frontend** | React | 18.2 | Component-driven user interface |
| **Build Tool** | Vite | 5.4 | Fast development server & optimized production asset bundling |
| **Styling** | Tailwind CSS & Lucide Icons | 3.4 / 0.3 | Responsive modern industrial UI design |
| **Animations** | Framer Motion | 11.0 | Fluid, accessible transitions and notifications |
| **Backend API** | Python / FastAPI | 3.12 / 0.110 | Asynchronous RESTful API backend with OpenAPI documentation |
| **Database Engine** | MariaDB Server | 13.0.2 / 10.11+ | ACID-compliant relational storage engine (InnoDB, `utf8mb4`) |
| **DB Driver & Pool**| SQLAlchemy + PyMySQL | 2.0 / 1.1 | Centralized `QueuePool` connection management with parameterized queries |
| **Cryptography** | Argon2-cffi | 23.1 | Memory-hard password hashing |

### 5. System Architecture

```mermaid
flowchart LR
    subgraph Client["User Workstation"]
        Browser["Web Browser (Edge / Chrome / Firefox)"]
    end

    subgraph Presentation["Frontend Layer (Port 5173 / 80)"]
        ReactApp["React 18 + Vite SPA\n(Tailwind CSS + Framer Motion)"]
    end

    subgraph Application["Backend Layer (Port 8000)"]
        FastAPI["FastAPI REST API (Python 3.12)\nUvicorn ASGI Server"]
        AuthModule["Argon2id Auth & Session Manager"]
        RepoModule["SQLAlchemy QueuePool + PyMySQL"]
    end

    subgraph Database["Data Layer (Port 3300 Dev / 3306 Prod)"]
        MariaDB[("MariaDB 13.0.2 Server\nInnoDB Engine (utf8mb4)\nImmutability Triggers")]
    end

    Browser -->|HTTP / HTTPS| ReactApp
    ReactApp -->|REST API Requests / JSON| FastAPI
    FastAPI --> AuthModule
    FastAPI --> RepoModule
    RepoModule -->|Parameterized TCP Connection| MariaDB
```

> [!IMPORTANT]
> **Zero Direct Database Exposure**: The React frontend **never** connects directly to MariaDB. All communication routes through the FastAPI backend over authenticated API sessions. MariaDB listens solely on localhost or internal private network interfaces.

---

## B. Complete Project Directory Structure

```text
Shift_log_V1-migrated/
├── .env.example                     # Environment template with dummy placeholders
├── README.md                        # Master comprehensive project documentation
├── QUICK_START.md                   # Concise quick reference guide for offline deployment
├── db_shell.py                      # Interactive MariaDB CLI shell for PowerShell terminal
│
├── start_all.bat                    # 1-Click launcher: starts backend, frontend & opens browser
├── start_backend.bat                # 1-Click backend launcher (FastAPI on Port 8000)
├── start_frontend.bat               # 1-Click frontend launcher (React Vite on Port 5173)
├── install_offline_dependencies.bat # 1-Click installer: installs Python packages 100% offline
├── run_tests.bat                    # 1-Click test runner: runs all 45 automated test suites
│
├── offline_bundle/                  # Pre-downloaded offline installation wheels
│   └── python_packages/             # 37 Python .whl files for offline pip installation
│
├── backend/                         # Python FastAPI Backend
│   ├── .env                         # Active backend environment configuration (ignored in VCS)
│   ├── .env.example                 # Duplicate backend configuration template
│   ├── requirements.txt             # Python backend dependencies
│   ├── pytest.ini                   # Pytest runner configuration
│   ├── app/                         # Core backend application package
│   │   ├── __init__.py
│   │   ├── main.py                  # FastAPI application entry point, middleware, routes
│   │   ├── config.py                # Environment configuration loader (Pydantic Settings)
│   │   ├── api/                     # REST API route handlers
│   │   │   ├── auth.py              # Login, logout, session verification endpoints
│   │   │   ├── shift_logs.py        # Shift log CRUD, KPI tracking & handover endpoints
│   │   │   ├── admin.py             # User provisioning, system analytics & audit queries
│   │   │   └── routes_departments.py# Main and Sub-department operational endpoints
│   │   ├── database/                # Database connection pool and automated schema bootstrap
│   │   │   ├── connection.py        # Centralized SQLAlchemy QueuePool & PyMySQL adapter
│   │   │   └── init_db.py           # Automated schema bootstrapping & verification
│   │   ├── schemas/                 # Pydantic domain & request/response validation schemas
│   │   │   ├── user.py              # User & credentials schemas
│   │   │   ├── shift_log.py         # Shift log, KPI & handover schemas
│   │   │   └── department.py        # Main & sub-department schemas
│   │   ├── repositories/            # Data access layer (parameterized SQL queries)
│   │   │   ├── user_repo.py         # User & session SQL operations
│   │   │   ├── shift_log_repo.py    # Shift log & multiple KPI SQL operations
│   │   │   ├── department_repo.py   # Main and sub-department hierarchy SQL operations
│   │   │   └── audit_repo.py        # Append-only audit SQL operations
│   │   └── services/                # Business logic, outcome evaluation & Outlook mail dispatch
│   │       ├── auth_service.py      # Argon2id password hashing and session tokens
│   │       ├── shift_service.py     # Handover rules, live KPI calculations & today shifts
│   │       └── admin_service.py     # Administrative management and analytics
│   └── tests/                       # Automated backend test suite (45 tests, 100% pass)
│
├── database/                        # Database Schema Definitions & Migrations
│   ├── mariadb_schema.sql           # Canonical MariaDB schema (InnoDB, utf8mb4)
│   └── migrations/                  # Incremental schema evolution scripts (001 to 004)
│
└── frontend/                        # React 18 + Vite User Interface
    ├── package.json                 # Node.js project manifest & dependencies
    ├── node_modules/                # Complete pre-installed Node.js dependencies
    ├── dist/                        # Production build output directory
    └── src/                         # React application source code
        ├── App.jsx                  # Root router with role-based protected navigation
        ├── components/              # Shared UI components & layout
        │   ├── dashboard/           # TodayShiftLogsSection (3 fixed cards, KPI tracking)
        │   └── layout/              # Navbar and Sidebar with unified navigation
        └── pages/                   # Application pages (Supervisor & Admin)
            ├── LoginPage.jsx
            ├── supervisor/          # SupervisorDashboard, LogFormModal, LogDetailModal
            └── admin/               # TodayShiftsAdminPage, AdminDashboard, AllLogsPage,
                                     # MainDepartmentPage, SubDepartmentPage, ShiftManagementPage,
                                     # SupervisorManagementPage, AdminManagementPage, AuditLogPage
```

---

## C. Prerequisites & System Requirements

### 1. Windows Development Environment
Verify each component in Windows PowerShell before proceeding:

| Tool | Minimum Version | Verification Command | Expected Output |
|---|---|---|---|
| **OS** | Windows 10/11 (64-bit) | `[System.Environment]::OSVersion.Version` | `10.0...` |
| **Python** | 3.12.x | `python --version` | `Python 3.12.x` |
| **Node.js** | 18.18+ or 20.x | `node -v` | `v18.x.x` or `v20.x.x` |
| **npm** | 9.x+ or 10.x | `npm -v` | `9.x.x` or `10.x.x` |
| **MariaDB** | 10.11+ / 13.0.2 | `mariadb --version` | `mariadb ... Distrib 13.0.2...` |

### 2. Red Hat Linux (RHEL 8/9) Environment
Verify via PuTTY terminal on your RHEL virtual machine:

| Tool | Command | Expected Output |
|---|---|---|
| **RHEL Version** | `cat /etc/redhat-release` | `Red Hat Enterprise Linux release 8.x` or `9.x` |
| **Python 3** | `python3 --version` | `Python 3.9.x` to `3.12.x` |
| **Node.js** | `node --version` | `v18.x.x` or higher |
| **MariaDB Server**| `rpm -qa | grep mariadb-server` | `mariadb-server-...` |
| **systemd** | `systemctl --version` | `systemd 239` or higher |

### 3. Corporate IT & DBA Approval Matrix
When deploying in corporate enterprise environments, the following actions require explicit sign-off:

| Scope | Action | Approval Level | Risk Mitigation |
|---|---|---|---|
| **Network** | Opening port 80/443 in corporate firewall | Network Security | External exposure strictly restricted to corporate VPN |
| **Database** | Provisioning user `shift_app` in MariaDB | Database Administrator (DBA) | User granted least-privilege access restricted to `shift_logbook` only |
| **Server** | Creating systemd service file `/etc/systemd/system/` | Linux System Administrator | Runs as unprivileged service account `shiftapp` |
| **SELinux** | Granting Nginx reverse proxy network connect permission | Linux Security Admin | Enabled specifically via `setsebool -P httpd_can_network_connect 1` |

---

## D. Offline Air-Gapped Transfer & VM Deployment Guide (Zero-Knowledge, No Internet)

> **Important**: This section is written step-by-step for users with **zero technical knowledge** transferring ShiftLog Pro from a development machine to an **offline Virtual Machine (VM)** via an **Office Laptop**.

---

### 1. Understanding the 3-Step Transfer Flow
```text
┌─────────────────────────┐          ┌─────────────────────────┐          ┌─────────────────────────┐
│   1. CURRENT MACHINE    │          │    2. OFFICE LAPTOP     │          │    3. TARGET VM (OFFLINE)│
│  (Has Internet Access)  │          │  (Intermediate Bridge)  │          │  (NO Internet Access!)  │
│                         │          │                         │          │                         │
│  • All files prepared   │   USB    │  • Insert USB drive     │ RDP/Share│  • Install Python pkgs  │
│  • 37 wheels bundled    │ ───────► │  • Copy to VM folder or │ ───────► │    from local wheels    │
│  • node_modules ready   │          │    Remote Desktop share │          │  • Run 1-Click launcher │
└─────────────────────────┘          └─────────────────────────┘          └─────────────────────────┘
```

---

### 2. What Is Already Pre-Bundled in Your Project Folder
You do **not** need to search for or download packages manually. Everything is already inside:
- **`offline_bundle\python_packages\`**: Contains all 37 pre-compiled Python `.whl` files.
- **`frontend\node_modules\`**: Contains the full pre-installed React libraries.
- **`frontend\dist\`**: Contains the pre-compiled production web assets.
- **`install_offline_dependencies.bat`**: 1-Click installer script for Python packages (no internet required).
- **`start_all.bat`**: 1-Click application launcher that starts everything and opens your web browser.
- **`run_tests.bat`**: 1-Click automated test runner (verifies all 45 test suites).

---

### Step-by-Step Instructions:

#### Step 1: Copy the Project from Your Current PC
1. Plug your USB drive (or external drive) into your current PC.
2. Open File Explorer to:
   ```text
   C:\Users\bhara\Desktop\VM\Shift_log_V1-migrated
   ```
3. Copy the entire `Shift_log_V1-migrated` folder directly onto your USB drive.
   *(Or right-click &rarr; **Send to** &rarr; **Compressed (zipped) folder**, then copy the ZIP file to the USB drive).*
4. Safely eject the USB drive.

---

#### Step 2: Transfer from Office Laptop to the Target VM
1. Insert the USB drive into your **Office Laptop**.
2. Transfer the folder into your **Target VM** using your company's approved method:
   - **Method A (Shared Folder)**: In VMware/VirtualBox, copy into the VM Shared Folder.
   - **Method B (Remote Desktop / RDP)**: In Remote Desktop Connection (`mstsc.exe`), open **Show Options** &rarr; **Local Resources** &rarr; **More...** &rarr; check **Drives**. When connected to the VM, copy from your USB drive and paste into the VM drive.
   - **Method C (USB Passthrough)**: Attach the USB drive directly into the VM window.
3. Paste the folder on the VM at:
   ```text
   C:\Shift_log_V1-migrated
   ```
   *(If it was zipped, right-click &rarr; **Extract All...** to `C:\Shift_log_V1-migrated`).*

---

#### Step 3: Prerequisites on the Offline VM (Installed Once)
Ensure these standard runtimes are installed on the VM:
1. **Python 3.12 (64-bit)**:
   - When running the installer, **check this box**:
     `☑️ Add python.exe to PATH`
2. **Node.js 18+ or 20+ (LTS)**:
   - Standard installer (Next &rarr; Next &rarr; Finish).
3. **MariaDB 10.11+ / 13.0.2**:
   - Ensure the MariaDB Windows Service is running.

---

#### Step 4: Install Python Packages Offline (Zero Internet!)
Open the folder `C:\Shift_log_V1-migrated` on the VM:
- **Easiest**: Simply **double-click** `install_offline_dependencies.bat`!
- **Or via PowerShell**:
  ```powershell
  cd C:\Shift_log_V1-migrated
  pip install --no-index --find-links=offline_bundle/python_packages -r backend/requirements.txt
  ```
- *Why does this work?* Pip installs from the 37 local `.whl` files inside `offline_bundle\python_packages` without requesting anything from the internet.

---

#### Step 5: Configure Database Connection
Open `backend\.env` in Notepad:
```ini
DB_HOST=127.0.0.1
DB_PORT=3300
DB_NAME=shift_logbook
DB_USER=shift_app
DB_PASSWORD=ShiftApp@2026Secure!
```
- If your MariaDB uses default port `3306`, change `DB_PORT=3300` to `DB_PORT=3306`.
- Test connection in PowerShell:
  ```powershell
  python db_shell.py
  ```
  Type `status`, press Enter, then type `exit`.

---

#### Step 6: Launch ShiftLog Pro (1-Click!)
In `C:\Shift_log_V1-migrated`, **double-click**:
👉 **`start_all.bat`**

This 1-click launcher automatically:
1. Starts the Python FastAPI backend on `http://127.0.0.1:8000`.
2. Starts the React frontend on `http://localhost:5173`.
3. Opens your default web browser directly to the login page!

---

#### Step 7: Log In
Open your browser to **`http://localhost:5173`**:
- **System Administrator**: Username: `admin` | Password: `AdminSecure@2026`
- **Shift Supervisor**: Username: `supervisor1` | Password: `Supervisor@2026`
- **Shift Supervisor**: Username: `ManojBharambe` | Password: `Supervisor@2026`

---

#### Step 8: Run the Automated Verification Tests
Double-click **`run_tests.bat`** OR run:
```powershell
python -m pytest backend/tests -v
```
Expected output: **45 passed (100% success rate)**!

### Step 8: Verify MariaDB Service is Running
```powershell
Get-Service -Name *mariadb*
```
- **Expected Output:** Status shows `Running`.
- **Troubleshooting:** If stopped, run:
  ```powershell
  Start-Service -Name MariaDB
  ```

### Step 9: Connect to MariaDB as Root
Open the MariaDB Command Line Client:
```powershell
mariadb -u root -P 3300 -p
```
- Enter your MariaDB root password when prompted.
- **Expected Output:** `MariaDB [(none)]>` prompt.

### Step 10: Create Application Database (MariaDB SQL)
In the `MariaDB [(none)]>` prompt, execute:
```sql
CREATE DATABASE IF NOT EXISTS shift_logbook 
CHARACTER SET utf8mb4 
COLLATE utf8mb4_unicode_ci;
```
- **Expected Output:** `Query OK, 1 row affected`.

### Step 11: Create Dedicated Application User (MariaDB SQL)
```sql
CREATE USER IF NOT EXISTS 'shift_app'@'127.0.0.1' IDENTIFIED BY 'ShiftApp@2026Secure!';
```
- **Expected Output:** `Query OK, 0 rows affected`.

### Step 12: Grant Least-Privilege Permissions (MariaDB SQL)
```sql
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, INDEX, ALTER, DROP, TRIGGER 
ON shift_logbook.* TO 'shift_app'@'127.0.0.1';

FLUSH PRIVILEGES;
EXIT;
```
- **Expected Output:** `Query OK, 0 rows affected. Bye`.

### Step 13: Apply Canonical MariaDB Schema
Apply the schema directly using the dedicated application user:
```powershell
cmd /c "mariadb -u shift_app -P 3300 -pShiftApp@2026Secure! shift_logbook < database\mariadb_schema.sql"
```
- **What it does:** Creates all 9 tables, indexes, constraints, and audit immutability triggers.

### Step 14: Verify Database Tables & Seed State
Run the automated verification script:
```powershell
backend\.venv\Scripts\python backend\scripts\verify_mariadb.py
```
- **Expected Output:**
  ```text
  [PASS] Connected to MariaDB version: 13.0.2-MariaDB
  [PASS] All 9 required tables exist
  [PASS] Audit log immutability triggers verified
  [PASS] User 'admin' password verification: True
  [PASS] User 'supervisor1' password verification: True
  ```

### Step 15: Start the Python Backend Server
In your first PowerShell window, start Uvicorn:
```powershell
backend\.venv\Scripts\uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
- **Expected Output:**
  ```text
  INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
  INFO:     Application startup complete.
  ```

### Step 16: Start the React Frontend Server
Open a **second PowerShell window**, navigate to the project directory, and start Vite:
```powershell
cd C:\Users\bhara\Desktop\VM\Shift_log_V1\frontend
npm run dev
```
- **Expected Output:**
  ```text
    VITE v5.4.21  ready in 245 ms
    ➜  Local:   http://localhost:5173/
    ➜  Network: use --host to expose
  ```

### Step 17: Open the Application in Your Browser
Open Chrome, Edge, or Firefox and navigate to:
```text
http://localhost:5173
```
- You will see the **ShiftLog Pro** login page.

### Step 18: Verify Application Operations
1. **Admin Login**:
   - **Username:** `admin`
   - **Password:** `AdminSecure@2026`
   - **Verification:** Administrative dashboard loads, displaying department status, supervisor management, and audit log viewer.
2. **Supervisor Login**:
   - Log out from admin and sign in with:
   - **Username:** `supervisor1`
   - **Password:** `Supervisor@2026`
   - **Verification:** Shift log creation view loads. Create a new shift log or review pending handovers.

---

## E. MariaDB 13.0.2 Complete Beginner Guide

### 1. Fundamental Database Concepts
- **What is MariaDB?**: A high-performance, open-source relational database management system derived from MySQL. It manages structured data with ACID transaction guarantees.
- **What is a Database?**: A named logical storage container (`shift_logbook`) holding tables and security rules.
- **What is a Table?**: A structured grid with named columns and rows representing specific entities (e.g., `users`, `shift_logs`).
- **What is a Schema?**: The blueprint that defines table structures, column datatypes, primary keys, and relationships.
- **What is a Database User?**: An authentication identity defined in MariaDB (`'shift_app'@'127.0.0.1'`) that controls which clients can read and write data.
- **Host and Port**: `127.0.0.1` represents the local machine (localhost). Port `3300` (or `3306` on Linux) is the specific network communication socket where MariaDB listens for connections.
- **How Python Connects**: Python uses the `pymysql` driver pooled by `SQLAlchemy QueuePool`. Connections are kept warm and reused, preventing overhead while enforcing parameterized safety.

### 2. Administrator Commands & User Provisioning

Log in as root:
```bash
mariadb -u root -P 3300 -p
```

Useful inspection SQL queries:
```sql
-- 1. Check current MariaDB version and active user
SELECT VERSION(), CURRENT_USER();

-- 2. List all databases on this server
SHOW DATABASES;

-- 3. Switch to the ShiftLog database
USE shift_logbook;

-- 4. List all tables in shift_logbook
SHOW TABLES;

-- 5. Inspect structure of shift_logs table
DESCRIBE shift_logs;

-- 6. Check active database users and authentication plugins
SELECT user, host, plugin FROM mysql.user;

-- 7. View permissions granted to the application user
SHOW GRANTS FOR 'shift_app'@'127.0.0.1';

-- 8. View active connection processes
SHOW PROCESSLIST;
```

### 3. MariaDB CLI vs. MySQL Workbench
- **MariaDB CLI (`mariadb` / `mysql`)**: Built-in command line terminal. Fast, light, operates identically on Windows and headless Linux servers.
- **MySQL Workbench**: Optional desktop Graphical User Interface (GUI) tool. Useful for visual ER diagram viewing.
- **Note**: Installing Workbench is completely optional. The FastAPI backend connects directly to MariaDB over TCP sockets; it does not depend on Workbench.

### 4. Dedicated Interactive PowerShell Shell (`db_shell.py`)
To inspect MariaDB data without memorizing complex command-line syntax, run our built-in interactive shell from PowerShell:

```powershell
backend\.venv\Scripts\python db_shell.py
```
- Connects automatically using your `.env` configuration.
- Provides commands like `SHOW TABLES;`, `DESCRIBE users;`, and `SELECT * FROM departments;`.
- Type `exit` to quit.

---

## F. Environment Configuration (`.env`)

Configuration settings reside in `backend/.env`. The application reads these variables via `backend/app/config.py` using Pydantic Settings.

| Variable Name | Purpose | Example Value | Required | Where Configured |
|---|---|---|:---:|---|
| `ENVIRONMENT` | Running mode (`development`, `production`, `test`) | `development` | Yes | `backend/.env` |
| `HOST` | Backend host IP binding | `127.0.0.1` (Windows) / `0.0.0.0` (Linux) | Yes | `backend/.env` |
| `PORT` | Backend TCP listening port | `8000` | Yes | `backend/.env` |
| `DB_HOST` | MariaDB server host address | `127.0.0.1` | Yes | `backend/.env` |
| `DB_PORT` | MariaDB server TCP port | `3300` (Dev) / `3306` (Prod) | Yes | `backend/.env` |
| `DB_NAME` | MariaDB database name | `shift_logbook` | Yes | `backend/.env` |
| `DB_USER` | Dedicated application database username | `shift_app` | Yes | `backend/.env` |
| `DB_PASSWORD` | Database user password | `ShiftApp@2026Secure!` | Yes | `backend/.env` |
| `DB_CHARSET` | Character encoding | `utf8mb4` | Yes | `backend/.env` |
| `DB_POOL_SIZE` | Persistent pooled connections | `5` | No (Default: 5) | `backend/.env` |
| `DB_MAX_OVERFLOW`| Overflow connections allowed under load | `5` | No (Default: 5) | `backend/.env` |
| `SECRET_KEY` | HMAC secret key for signing session tokens | *(Random 32+ characters)* | Yes | `backend/.env` |
| `SESSION_COOKIE_NAME`| Name of session cookie sent to browser | `shift_session_id` | Yes | `backend/.env` |
| `SESSION_MAX_AGE_SECONDS`| Session lifetime before automatic logout | `43200` (12 hours) | Yes | `backend/.env` |
| `SESSION_SECURE_COOKIE`| Enforce HTTPS-only cookie transmission | `false` (Dev) / `true` (Prod) | Yes | `backend/.env` |
| `LOGIN_RATE_LIMIT_MAX_ATTEMPTS`| Max failed attempts before lockout | `5` | Yes | `backend/.env` |
| `CORS_ALLOWED_ORIGINS`| Allowed browser frontend domains | `http://localhost:5173` | Yes | `backend/.env` |

> [!CAUTION]
> **Secret Management Rules**: Never commit `.env` files to source code repositories. Never hardcode credentials in frontend JavaScript, as frontend files are downloaded and viewable by any browser client.

---

## G. Red Hat Linux VM Deployment Guide (Corporate Production)

This guide walks through deploying the application on a corporate Red Hat Enterprise Linux (RHEL 8/9) virtual machine.

### Step 1: Connect via PuTTY
1. Open PuTTY on your Windows workstation.
2. In the **Host Name** field, enter your Linux VM IP address (e.g., `10.20.30.40`).
3. Port: `22` (SSH). Click **Open**.
4. Log in with your corporate Linux user credentials.

### Step 2: Verify RHEL Version & User
```bash
cat /etc/redhat-release
whoami
```
- Ensure you have `sudo` privileges or access to an authorized administrator.

### Step 3: Verify Python 3 & pip
```bash
python3 --version
pip3 --version
```
- If Python 3.11/3.12 is missing, coordinate with your IT administrator to install via `sudo dnf install -y python3.12 python3.12-pip`. *(Requires IT Approval)*

### Step 4: Verify Node.js & npm (for frontend building)
```bash
node -v
npm -v
```

### Step 5: Verify MariaDB Service Status
```bash
sudo systemctl status mariadb
```
- If stopped: `sudo systemctl start mariadb && sudo systemctl enable mariadb`

### Step 6: Create Application Database and User
Log into MariaDB as root/admin:
```bash
sudo mariadb -u root -p
```
Run the following SQL commands:
```sql
CREATE DATABASE IF NOT EXISTS shift_logbook CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'shift_app'@'127.0.0.1' IDENTIFIED BY 'CorporateProdPassword@2026!';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, INDEX, ALTER, DROP, TRIGGER ON shift_logbook.* TO 'shift_app'@'127.0.0.1';
FLUSH PRIVILEGES;
EXIT;
```

### Step 7: Deploy Application Files
Place the project directory in `/opt/shiftlog`:
```bash
sudo mkdir -p /opt/shiftlog
sudo chown -R $USER:$USER /opt/shiftlog
cd /opt/shiftlog
```

### Step 8: Apply MariaDB Schema
```bash
mariadb -u shift_app -p'CorporateProdPassword@2026!' shift_logbook < database/mariadb_schema.sql
```

### Step 9: Configure Production Virtual Environment & Dependencies
```bash
python3 -m venv backend/.venv
source backend/.venv/bin/activate
pip install --upgrade pip
pip install -r backend/requirements.txt
```

### Step 10: Configure Production Backend `.env`
```bash
cp backend/.env.example backend/.env
nano backend/.env
```
Ensure production values are set:
```ini
ENVIRONMENT=production
HOST=127.0.0.1
PORT=8000
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=shift_logbook
DB_USER=shift_app
DB_PASSWORD=CorporateProdPassword@2026!
SESSION_SECURE_COOKIE=true
CORS_ALLOWED_ORIGINS=https://shiftlog.company.internal
```

### Step 11: Build Frontend for Production
```bash
cd /opt/shiftlog/frontend
npm install
npm run build
```
- Production static files are generated in `/opt/shiftlog/frontend/dist`.

### Step 12: Configure systemd Service for Backend
Create a service definition file:
```bash
sudo nano /etc/systemd/system/shiftlog-backend.service
```
Paste the following unit configuration:
```ini
[Unit]
Description=ShiftLog Pro FastAPI Backend Service
After=network.target mariadb.service

[Service]
Type=simple
User=shiftapp
Group=shiftapp
WorkingDirectory=/opt/shiftlog
ExecStart=/opt/shiftlog/backend/.venv/bin/uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
Restart=always
RestartSec=5
EnvironmentFile=/opt/shiftlog/backend/.env

[Install]
WantedBy=multi-user.target
```
Reload and start:
```bash
sudo systemctl daemon-reload
sudo systemctl start shiftlog-backend
sudo systemctl enable shiftlog-backend
```

### Step 13: Configure Nginx Reverse Proxy
Install and configure Nginx:
```bash
sudo nano /etc/nginx/conf.d/shiftlog.conf
```
Add server block:
```nginx
server {
    listen 80;
    server_name shiftlog.company.internal;

    # Frontend Static Files
    location / {
        root /opt/shiftlog/frontend/dist;
        index index.html;
        try_files $uri $uri/ /index.html;
    }

    # Backend API Reverse Proxy
    location /api/ {
        proxy_pass http://127.0.0.1:8000/api/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### Step 14: Configure SELinux & Firewall (Strictly Preserved)
Do **not** disable SELinux or firewalld. Allow specific required ports:
```bash
# Allow Nginx network outbound proxy connections
sudo setsebool -P httpd_can_network_connect 1

# Open HTTP and HTTPS ports in firewall
sudo firewall-cmd --permanent --add-service=http
sudo firewall-cmd --permanent --add-service=https
sudo firewall-cmd --reload

# Start and enable Nginx
sudo systemctl restart nginx
sudo systemctl enable nginx
```

---

## H. Application Startup and Shutdown Procedures

### HOW TO START THE APPLICATION

#### Option A: 1-Click Startup (Recommended for Beginners)
In your project directory, simply **double-click**:
👉 **`start_all.bat`**
- It starts the Python backend on `http://127.0.0.1:8000`.
- It starts the React frontend on `http://localhost:5173`.
- It opens your web browser automatically to `http://localhost:5173`.

#### Option B: Manual Two-Terminal Launch:
1. **Verify MariaDB is Running**:
   ```powershell
   Get-Service -Name *mariadb*
   ```
2. **Start Backend (Terminal 1)**:
   Double-click `start_backend.bat` OR run:
   ```powershell
   cd C:\Shift_log_V1-migrated
   python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
   ```
   *Health Check:* Open `http://127.0.0.1:8000/api/health` &rarr; `{"status":"healthy","database":"connected"}`.
3. **Start Frontend (Terminal 2)**:
   Double-click `start_frontend.bat` OR run:
   ```powershell
   cd C:\Shift_log_V1-migrated\frontend
   npm run dev
   ```
4. **Access the Application**: Open your browser to `http://localhost:5173`.

#### On Red Hat Linux VM (Production Service):
```bash
sudo systemctl start mariadb
sudo systemctl start shiftlog-backend
sudo systemctl start nginx
```

---

### HOW TO STOP THE APPLICATION

#### On Windows:
1. Simply close the terminal command windows, OR
2. In each terminal window, press `Ctrl + C`, then type `Y` and press `Enter`.
3. If processes need to be force-closed:
   ```powershell
   taskkill /F /IM python.exe
   taskkill /F /IM node.exe
   ```

#### On Red Hat Linux VM (Production):
*(Requires Administrator Approval)*
```bash
sudo systemctl stop shiftlog-backend
sudo systemctl stop nginx
```

---

## I. Database Maintenance & Verification

### Safe Read-Only Verification Queries
Execute these queries safely in `db_shell.py` or the MariaDB CLI:

```sql
-- 1. Check department distribution
SELECT id, code, name, is_active FROM departments;

-- 2. Check total shift logs by shift type
SELECT shift_type, COUNT(*) AS total_logs FROM shift_logs GROUP BY shift_type;

-- 3. Check unachieved logs requiring handover
SELECT id, shift_date, shift_type, target_outcome, handover_status 
FROM shift_logs 
WHERE target_outcome = 'not_achieved';

-- 4. Review recent security audit events
SELECT id, entity_type, action, actor_username, timestamp 
FROM audit_logs 
ORDER BY id DESC LIMIT 10;
```

> [!WARNING]
> **Audit Immutability Notice**: The `audit_logs` table is protected by triggers. Any manual `UPDATE` or `DELETE` attempt executed directly in MariaDB will trigger an immediate exception: `ERROR 1644 (45000): Audit logs are immutable and cannot be updated/deleted.`

---

## J. Comprehensive Troubleshooting Guide

| Issue / Error | Meaning | How to Identify | Diagnostic Command | Safe Solution |
|---|---|---|---|---|
| **MariaDB connection refused** | Database server is not running or listening | Backend logs show `Can't connect to MySQL server on '127.0.0.1'` | `Test-NetConnection -ComputerName 127.0.0.1 -Port 3300` | Start service: `Start-Service -Name MariaDB` |
| **Access denied for user** | Invalid username or password in `.env` | Backend raises `pymysql.err.OperationalError (1045, ...)` | `mariadb -u shift_app -P 3300 -p` | Check `DB_PASSWORD` in `backend\.env` and match with MariaDB grants |
| **Unknown database** | Target database has not been created | Error code `1049: Unknown database 'shift_logbook'` | Run in MariaDB CLI: `SHOW DATABASES;` | Run `CREATE DATABASE shift_logbook;` and apply `mariadb_schema.sql` |
| **Incorrect port conflict** | Backend trying to connect to 3306 while MariaDB is on 3300 | Connection times out or connects to wrong MySQL instance | `netstat -ano \| findstr 3300` | Set `DB_PORT=3300` in `backend\.env` |
| **Port 8000 already in use** | An orphaned backend process is already running | `[WinError 10048] Only one usage of each socket address is normally permitted` | `Get-Process -Id (Get-NetTCPConnection -LocalPort 8000).OwningProcess` | Terminate old process: `Stop-Process -Id <PID> -Force` |
| **Port 5173 already in use** | Vite shifts to port 5174 automatically | Browser shows blank page or CORS rejection | Check Vite terminal output | Terminate older Node process or specify `--port 5173` |
| **Missing Python modules** | Dependencies not installed in active environment | `ModuleNotFoundError: No module named 'fastapi'` | `pip list` in active virtualenv | Run `pip install -r backend\requirements.txt` |
| **Virtualenv execution disabled** | PowerShell restricts execution of unsigned scripts | `Activate.ps1 cannot be loaded because running scripts is disabled` | `Get-ExecutionPolicy -Scope CurrentUser` | Run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` |
| **CORS errors in browser** | Frontend domain not whitelisted in backend | Browser console: `Cross-Origin Request Blocked` | Inspect network response headers in browser DevTools | Add frontend URL to `CORS_ALLOWED_ORIGINS` in `backend\.env` |
| **Session cookie rejected** | Cookie flagged `Secure` over unencrypted HTTP | User logs in successfully but is immediately prompted to log in again | Inspect Cookies in browser Application tab | Ensure `SESSION_SECURE_COOKIE=false` during HTTP local development |
| **Handover IDOR rejection** | Supervisor attempting to adopt log from different department | API returns HTTP 403 Forbidden | Check supervisor's assigned `department_id` | Supervised logs can only be acknowledged by supervisors within that department |
| **Missing corrective action** | Unachieved log created without required explanations | API returns HTTP 422 or MariaDB raises Check constraint error | Inspect request payload | Fill in `reason_not_achieved`, `responsible_person`, and `next_shift_instructions` |
| **SELinux blocking Nginx (Linux)** | Linux security module prevents reverse proxy connect | Nginx error log: `13: Permission denied while connecting to upstream` | `sudo ausearch -m avc -ts recent` | Run `sudo setsebool -P httpd_can_network_connect 1` |
| **Firewall blocking external access** | Corporate firewall blocks inbound traffic | PuTTY or browser times out | `sudo firewall-cmd --list-all` | Run `sudo firewall-cmd --permanent --add-service=http && sudo firewall-cmd --reload` |
| **Audit log trigger rejection** | Manual modification attempted on audit logs | Error 1644: `Audit logs are immutable` | Direct SQL UPDATE query on `audit_logs` | Normal security behavior; audit records cannot be altered or removed |

---

## K. Security Architecture & Compliance

1. **Argon2id Hashing**: Industry-standard memory-hard password derivation algorithm configured with time cost 2, memory cost 64 MB (65,536 KiB), and parallelism 1. Immune to GPU-accelerated brute-force attacks.
2. **Session Cookie Isolation**: Cryptographically secure, opaque random 64-character tokens stored in the `sessions` table. Transmitted exclusively via `HttpOnly` cookies (inaccessible to malicious JavaScript or XSS) with `SameSite=Lax` protection against Cross-Site Request Forgery (CSRF).
3. **Role-Based Authorization (RBAC)**: Enforced via FastAPI dependency injection guards on all administrative endpoints (`/api/admin/*`). Supervisors are strictly prevented from escalating privileges.
4. **Parameterized SQL Queries**: All queries execute via SQLAlchemy parameterized text constructs (`text(...)`) and PyMySQL bind parameters. Direct user input string concatenation is completely banned.
5. **Least-Privilege Database Permissions**: Application connects as `shift_app` with access restricted strictly to `shift_logbook`. Administrative database accounts (`root`) are never used by the runtime application.

---

## L. Frequently Asked Questions (FAQ)

#### Q1: Do I need to start MariaDB every time I boot my computer?
**A:** If MariaDB is configured as an automatic Windows Service, it starts automatically on boot. You can verify its status anytime by running `Get-Service -Name MariaDB` in PowerShell.

#### Q2: Is MySQL Workbench required to run ShiftLog Pro?
**A:** No. MySQL Workbench is an optional graphical desktop viewer. The Python FastAPI backend communicates directly with MariaDB over standard network sockets.

#### Q3: Does the React frontend connect directly to MariaDB?
**A:** Absolutely not. Browsers communicate solely with the FastAPI backend over REST API endpoints (`/api/*`). The database port is never exposed to the browser or public internet.

#### Q4: Why must I activate the Python virtual environment?
**A:** The virtual environment (`.venv`) isolates the project's specific library versions (FastAPI, PyMySQL, Argon2) from your machine's global Python installation, preventing dependency conflicts.

#### Q5: Where is the database password stored?
**A:** In the `backend/.env` file. This file stays strictly on your local machine or secure VM and is never committed to source control or exposed in frontend code.

#### Q6: How do I know whether the backend is running properly?
**A:** Open your browser and navigate to `http://127.0.0.1:8000/api/health`. You will receive a JSON response: `{"status": "healthy", "database": "connected"}`.

#### Q7: What happens if I close my PuTTY session on Linux?
**A:** If you started the backend manually in the foreground, closing PuTTY will terminate the process. In production, always run the backend as a `systemd` service (`shiftlog-backend.service`), which keeps running in the background indefinitely.

#### Q8: How can I safely restart the application on Windows?
**A:** Press `Ctrl + C` in both the backend and frontend PowerShell windows, then restart them using the startup commands in Section H.

#### Q9: How can I inspect database tables from PowerShell without third-party tools?
**A:** Run our built-in interactive shell: `backend\.venv\Scripts\python db_shell.py`.

#### Q10: How do I verify all automated tests are passing?
**A:** Run `backend\.venv\Scripts\pytest backend\tests -v` in PowerShell. All 28 tests must return `PASSED`.
