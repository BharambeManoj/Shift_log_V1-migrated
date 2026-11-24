# ShiftLog Pro — Application User Manual

## 1. System Overview

**ShiftLog Pro** is an enterprise-grade industrial shift logbook management platform designed for manufacturing operations. It provides strict department hierarchy isolation, KPI-driven shift performance tracking, supervisor handover continuity, and permanent audit compliance.

---

## 2. User Roles & Access Control

The platform enforces Role-Based Access Control (RBAC):

| Role | Permissions & Scope |
|---|---|
| **Supervisor** | Assigned strictly to one Main Department. Has access to log shifts for all Sub-Departments under that Main Department. Manages KPI targets, issues shift handovers to peer supervisors, acknowledges incoming shift handovers, and initiates Outlook email notifications. |
| **Admin** | Plant-wide governance. Configures Main Departments and Sub-Departments, registers and provisions supervisors, manages database-driven shifts (A, B, C timings), oversees plant-wide live operational logs, posts administrative guidance comments, and performs safe shift deactivations. |

---

## 3. Supervisor Workflows

### 3.1 Supervisor Dashboard & Today's Shift Logs
Upon logging in, the Supervisor lands on the unified Dashboard.
At the top is the **Today's Operational Shift Logs** section featuring **exactly three dedicated cards**:
1. **First Shift (A)** (e.g. 06:00 – 14:00)
2. **Second Shift (B)** (e.g. 14:00 – 22:00)
3. **Third Shift (C)** (e.g. 22:00 – 06:00)

#### Card Components:
- **Shift Timings & Code**: Shows shift name, badge, and configured operational hours.
- **KPI Metrics Counter**: Live summary of total KPIs logged, count of Achieved KPIs, and count of Missed KPIs.
- **Overall Shift Outcome**:
  - `Achieved` (Green): All recorded KPIs achieved their targets.
  - `Not Achieved` (Red): At least one KPI missed its target.
  - `No Logs` (Gray): No records entered for this shift today.
- **Supervisor Handover & Next Responsible Supervisor**:
  - Displays the assigned supervisor and the designated next supervisor (`Pending to <Supervisor Name>`).
- **KPI Table**: Itemized list of all KPIs with Target, Actual, and computed Outcome (`Achieved` / `Not Achieved`).
- **Direct Action Icons**:
  - 👁️ **View Details**: Opens full modal with KPI details, corrective actions, and audit trail.
  - ✉️ **Outlook Email**: Opens a pre-composed Outlook email draft in the user's desktop client with complete shift data formatted in a clean table (zero file downloads).
  - ✏️ **Edit / Acknowledge**: Direct access to edit entries or acknowledge pending handovers.

---

### 3.2 Logging a New Shift
Click **+ New Shift Log** from the dashboard or header navigation:

1. **Shift Information**:
   - **Main Department**: Pre-selected based on supervisor's assignment.
   - **Sub-Department**: Select specific line or functional cell (e.g., Inbound, Final Audit, CNC Milling).
   - **Shift Type & Date**: Select First Shift (A), Second Shift (B), or Third Shift (C) and the shift operational date.
2. **Task & Briefing Information**:
   - Enter Shift Task Summary and General Shift Briefing notes.
3. **Multiple KPI Entries**:
   - Each shift log can contain one or multiple KPIs.
   - For each KPI:
     - **KPI Name**: e.g., On-Time Dispatch, Safety Score, Scrap Rate.
     - **Target Value** & **Actual Value**.
     - **Measurement Direction**:
       - *Higher is Better*: System computes `Achieved` if `Actual >= Target`.
       - *Lower is Better*: System computes `Achieved` if `Actual <= Target`.
   - **Automatic Status Calculation**: The achievement status is strictly computed by the system based on mathematical values. Supervisors cannot manually override this calculation.
4. **Mandatory Failure Justification**:
   - If any KPI is calculated as `Not Achieved`, the form dynamically requires:
     - **Reason for Not Achievement** (Why did the KPI fail?)
     - **Corrective Action** (What corrective step was initiated?)
     - **Responsible Person** (Name of the owner assigned to the fix)
     - **Target Completion Date** (Deadline date)
5. **Shift Handover Assignment**:
   - Select the **Next Shift Supervisor** from the active department roster.
   - Add specific instructions for the incoming team.

---

### 3.3 Handover Acknowledgment Workflow
Continuity between shifts is strictly enforced:
1. When Shift A logs work with pending items, the handover status is set to `Pending Acknowledgment` assigned to the selected incoming supervisor.
2. When the incoming supervisor logs in, the shift card displays:
   `⚠️ Pending to <Incoming Supervisor Name> [ Acknowledge ]`
3. Clicking **Acknowledge** opens the confirmation modal. The incoming supervisor can enter acceptance remarks and confirm handover.
4. Once acknowledged, the status turns green:
   `✓ Acknowledged by <Supervisor Name> at <Timestamp>`

---

### 3.4 Email Notification Integration (Outlook)
Clicking the email icon generates a standards-compliant `mailto:` draft directly in Microsoft Outlook:
- **Subject**: `[Shift Handover] <Department> - <Shift Name> (<Date>)`
- **Body**: Formatted plain-text summary including Supervisor, Handover Status, all KPI targets vs actuals, outcomes, reasons for misses, and corrective actions.
- **Security & Privacy**: No file generation, no sensitive disk caching, and no external email relay credentials required.

---

## 4. Administrator Workflows

### 4.1 Department & Hierarchy Management
- **Main Departments**: Create operational manufacturing lines (e.g., Packaging & Logistics, Assembly Line 1).
- **Sub-Departments**: Group sub-processes under Main Departments.
- Safe deletion prevents orphan records if historical shift logs exist.

### 4.2 Supervisor Provisioning & Security
- **Create Supervisor**: Enter full name, unique corporate username, strong password, and assign to a Main Department.
- **Deactivate Supervisor**: Safely deactivate access without deleting historical shift logs attributed to the supervisor.
- **Reset Password**: Reset supervisor credentials with minimum password complexity enforcement.

### 4.3 Database-Driven Shifts
- Configure Shift Names, Shift Codes (`A`, `B`, `C`), Start Times (`06:00`), and End Times (`14:00`).
- Updates immediately reflect across all supervisor entry forms and dashboard cards.

### 4.4 Admin Comments & Operational Oversight
- Administrators can review any shift log across the plant and add administrative feedback comments.
- Comments are appended to the shift log's permanent historical record with administrator username and timestamp.

---

## 5. Safe Shift Deletion & Historical Data Preservation

To comply with industrial quality standards (ISO 9001 / IATF 16949):
- **Permanent Business Record Integrity**: Shift logs with historical operational data cannot be deleted.
- **Deactivation Protection**: Shifts and departments can only be deactivated, never wiped from history.
- **Immutable Audit Trail**: All authentication events, shift creations, updates, handovers, and comments are logged to an append-only `audit_logs` table protected by database triggers.
