# 🚀 ShiftLog Pro — Production VM Quick Start Guide

> **Zero-Knowledge, Step-by-Step Guide for Transferring and Running ShiftLog Pro on the Company Linux VM (Zero Internet Required).**

---

## 📌 Executive Summary

- **Target Server**: `chkvm00048.apac.bosch.com` (`10.168.159.236`)
- **Linux Username**: `rbadmin_app1`
- **Application Directory**: `/opt/shiftlog`
- **External URL**: `http://10.168.159.236:8443/login`
- **Single Command to Run**: `python run.py`
- **Detailed Step-by-Step Guide**: See 📖 [docs/QUICK_START_GUIDE.md](file:///docs/QUICK_START_GUIDE.md)

```text
[ Windows Dev Machine ]          [ Office Laptop ]              [ Target Linux VM ]
(shiftlog_deployment.zip) ──►  (WinSCP Transfer)  ──► (/opt/shiftlog)
                                                                 │
                                                                 ▼
                                                         python run.py
                                                         (Unified Port 8443)
```

---

## ⚡ 5-Step Linux VM Quick Start

### Step 1: Transfer Archive via WinSCP
1. Connect via **WinSCP** to `10.168.159.236` with user `rbadmin_app1`.
2. Transfer `shiftlog_deployment.zip` to `/opt/shiftlog`.
3. In PuTTY, extract the files:
   ```bash
   cd /opt/shiftlog
   unzip -o shiftlog_deployment.zip
   ```

### Step 2: Install Python Dependencies (100% Offline)
```bash
cd /opt/shiftlog
bash install_linux.sh
```
*(Installs all 37 pre-downloaded Linux `manylinux` wheels from `wheels/` into `.venv`)*

### Step 3: Verify Environment (`.env`)
```bash
nano /opt/shiftlog/.env
```
*(Verify DB credentials, `PORT=8443`, and save with `Ctrl+O`, `Enter`, `Ctrl+X`)*

### Step 4: Run the Application
```bash
source .venv/bin/activate
python run.py
```

### Step 5: (Optional) Run as systemd Service
```bash
sudo cp deployment/shiftlog.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now shiftlog
sudo systemctl status shiftlog
```

Access the application in your browser:
👉 **`http://10.168.159.236:8443/login`**

---

## 📌 Executive Summary of the Transfer Process

You are moving the project across 3 machines:
```text
[ Current PC ]                [ Office Laptop ]                 [ Target VM (No Internet) ]
(Has Internet,               (Intermediate Bridge,             (Offline Environment,
 Files Prepared Here) ──►      Copy to USB / Share)   ──►       Run ShiftLog Pro Here)
```

Everything required to run **100% offline** is already pre-packaged inside this folder:
- ✅ **Offline Python Packages**: All 37 `.whl` files are downloaded in `offline_bundle\python_packages`.
- ✅ **Pre-installed Frontend**: Complete `frontend\node_modules` folder and built `frontend\dist` assets are included.
- ✅ **1-Click Launchers**: Double-clickable `.bat` scripts to install, run, and test.

---

## 🗂️ PHASE 1: Prepare the Project on Your Current PC

1. **Verify Your Folder**:
   The folder is: `C:\Users\bhara\Desktop\VM\Shift_log_V1-migrated`
2. **Make a ZIP or Direct USB Copy**:
   - Plug in a USB flash drive or external SSD.
   - Right-click the `Shift_log_V1-migrated` folder &rarr; **Send to** &rarr; **Compressed (zipped) folder** (or directly copy the whole folder onto your USB drive).
   - Ensure the `offline_bundle` and `frontend\node_modules` directories are included.

---

## 💼 PHASE 2: Transfer from Office Laptop to Target VM

1. Connect the USB drive to your **Office Laptop**.
2. Transfer the folder into your **Target VM** using whichever method your IT environment allows:
   - **Method A (Shared Folder)**: Copy into the VM shared folder (e.g., `\\vmware-host\Shared Folders` or VirtualBox Shared Folder).
   - **Method B (Remote Desktop / RDP)**: Enable clipboard drive sharing in Remote Desktop Connection (`mstsc.exe` &rarr; Local Resources &rarr; Drives) and paste it into the VM.
   - **Method C (USB Passthrough)**: Attach the USB drive directly into the VM.
3. On the VM, place the folder in a clean, simple location, such as:
   ```text
   C:\Shift_log_V1-migrated
   ```
   *(Or on your VM Desktop)*

---

## ⚙️ PHASE 3: One-Time Prerequisites on the Target VM

The VM needs these installed (your IT or software catalog can install them once):

### 1. Python 3.12 (64-bit)
- When installing Python on Windows, **YOU MUST CHECK THIS BOX**:
  - `☑️ Add python.exe to PATH` (at the bottom of the first installer screen).
- To verify in PowerShell:
  ```powershell
  python --version
  ```
  Expected output: `Python 3.12.x`

### 2. Node.js 18+ or 20+ (LTS 64-bit)
- Standard Next &rarr; Next &rarr; Finish installation.
- To verify in PowerShell:
  ```powershell
  node --version
  npm --version
  ```

### 3. MariaDB Database (Version 10.11+ or 13.0.2)
- Ensure MariaDB service is running.
- The default credentials configured in `backend\.env` are:
  - **Host**: `127.0.0.1` (or your internal VM database IP)
  - **Port**: `3300` (or `3306`)
  - **Database Name**: `shift_logbook`
  - **Username**: `shift_app`
  - **Password**: `ShiftApp@2026Secure!`

> [!TIP]
> If your MariaDB runs on port `3306` instead of `3300`, open `backend\.env` in Notepad and change `DB_PORT=3300` to `DB_PORT=3306`.

---

## 🛠️ PHASE 4: Setup & Run on the Offline VM (Step-by-Step)

### Step 1: Install Python Packages (Zero Internet Needed!)
Open your project folder `C:\Shift_log_V1-migrated` in File Explorer:

- **Option A (Double-Click)**:
  Double-click `install_offline_dependencies.bat`.
  It will automatically install all 37 Python packages from the local `offline_bundle\python_packages` folder.
- **Option B (PowerShell)**:
  Open PowerShell in `C:\Shift_log_V1-migrated`:
  ```powershell
  pip install --no-index --find-links=offline_bundle/python_packages -r backend/requirements.txt
  ```
  *Result:* All dependencies (`fastapi`, `uvicorn`, `pydantic`, `argon2-cffi`, `sqlalchemy`, `pymysql`, `cryptography`, etc.) are installed without connecting to the internet.

---

### Step 2: Initialize / Verify the Database
To verify that the database is reachable and tables exist:
1. Open PowerShell in `C:\Shift_log_V1-migrated`:
   ```powershell
   python db_shell.py
   ```
2. Type `status` and press Enter to check the connection.
3. Type `departments` to see default manufacturing departments.
4. Type `exit` to close the shell.

*(If the tables do not exist yet on the fresh VM, the backend automatically creates and seeds them the first time it starts!)*

---

### Step 3: Launch the Application

#### 🎯 Option 1: The 1-Click Method (Recommended)
In the project folder, simply **double-click**:
👉 **`start_all.bat`**

This automatically:
1. Starts the Python FastAPI Backend server on port `8000`.
2. Starts the React Frontend server on port `5173`.
3. Opens your default browser directly to `http://localhost:5173`.

---

#### 💻 Option 2: The Two-Terminal Method (Manual)
If you prefer running terminals manually:

**Terminal 1 (Backend API):**
Double-click `start_backend.bat` OR run in PowerShell:
```powershell
cd C:\Shift_log_V1-migrated
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
*Verification:* Open `http://127.0.0.1:8000/api/health` in your browser. Expected response:
```json
{"status": "healthy", "database": "connected"}
```

**Terminal 2 (React Frontend):**
Double-click `start_frontend.bat` OR run in PowerShell:
```powershell
cd C:\Shift_log_V1-migrated\frontend
npm run dev
```

Now open your web browser to:
👉 **`http://localhost:5173`**

---

## 🔑 Login Credentials

| Role | Username | Password | What You Can Do |
|---|---|---|---|
| **System Administrator** | `admin` | `AdminSecure@2026` | Full management: Main Departments, Sub-Departments, Shifts, Supervisors, Admin Accounts, and Audit Trail Ledger |
| **Shift Supervisor** | `supervisor1` | `Supervisor@2026` | Today's Shift Logs, KPI logging, email dispatch, and handover acknowledgement |
| **Shift Supervisor** | `ManojBharambe` | `Supervisor@2026` | Operational supervisor account |

---

## 🧪 Run Automated Health Verification (45 Tests)

To confirm that the entire system is functioning properly on the VM:
- Double-click **`run_tests.bat`** OR run:
  ```powershell
  python -m pytest backend/tests -v
  ```
- **Expected result**: `45 passed (100% success rate)`

---

## ❓ Frequently Asked Questions & Troubleshooting for Beginners

### Q1: "Command 'python' is not recognized"
- **Reason**: Python was installed without checking `Add python.exe to PATH`.
- **Fix**: Re-run the Python 3.12 installer, choose **Modify**, and check the box **Add Python to environment variables**.

### Q2: "Database connection failed / could not connect to MariaDB"
- **Fix**: Open `backend\.env` in Notepad:
  - Check `DB_HOST`: If MariaDB is on the same VM, use `127.0.0.1`.
  - Check `DB_PORT`: Set `3300` or `3306` according to your MariaDB port.
  - Test connectivity in PowerShell using `python db_shell.py`.

### Q3: "Port 8000 or 5173 is already in use"
- **Fix**: An earlier instance of the server is still running. In PowerShell, terminate existing processes:
  ```powershell
  taskkill /F /IM python.exe
  taskkill /F /IM node.exe
  ```
  Then double-click `start_all.bat` again.

---

## 📁 Key File Reference Table

| File / Folder | Purpose |
|---|---|
| `start_all.bat` | 1-Click launcher that starts backend, frontend, and browser |
| `start_backend.bat` | Starts only the Python FastAPI server (Port 8000) |
| `start_frontend.bat` | Starts only the React Vite frontend (Port 5173) |
| `install_offline_dependencies.bat` | Installs Python packages offline from `offline_bundle` |
| `run_tests.bat` | Runs all 45 automated pytest test suites |
| `offline_bundle\python_packages\` | Contains all 37 `.whl` files for 100% offline pip install |
| `frontend\node_modules\` | Complete pre-installed Node.js dependencies |
| `backend\.env` | Database and server configuration settings |
| `db_shell.py` | Interactive diagnostic console to check database tables |
