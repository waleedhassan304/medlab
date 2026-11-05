# PHASE 3, 4 & 5 HANDOVER DOCUMENTATION
## MedLab LIMS: REST APIs, Celery Tasks, Frontend Interface & Desktop Installer

---

### 1. Master Reference Note: Screen Specifications Blueprint
> [!IMPORTANT]
> **Complete Screen Specifications Reference Document:**
> **`D:\Lab software\lab_screen_specifications.md`** contains the full, authoritative specification of all **60 numbered screens**, including:
> * Exact wireframe text and UI button copy in `[brackets]`
> * Detailed data tables with real clinical and financial sample rows (CBC, LFT, Lipid, Dues, Commissions)
> * Front-end component hierarchies, color indicators (Green for normal, Blue for critical low, Crimson for critical high, Amber for delta flags)
> * Backend routing logic, automated clinical calculation equations, Westgard rules, and audit trail definitions.

---

### 2. Phase 3 Deliverables: Core API Services, Calculation Engine & Celery Tasks
1. **Standardized Clinical Calculators (`apps/clinical/calculators.py`)**:
   - **Friedewald Equation**: Calculates LDL Cholesterol from Total Cholesterol, HDL, and Triglycerides ($\text{LDL} = \text{Chol} - \text{HDL} - \frac{\text{TG}}{5}$).
   - **2021 CKD-EPI Equation**: Age- and sex-stratified race-free eGFR calculation for renal function assessment.
   - **Mentzer Index**: Automated microcytic anemia differentiation ($\frac{\text{MCV}}{\text{RBC}}$) flagging beta-thalassemia trait vs iron deficiency.
   - **Absolute Neutrophil Count (ANC)**: Computes immune competency from total leukocyte count and neutrophil percentages.

2. **Celery Asynchronous Tasks (`apps/clinical/tasks.py`)**:
   - `generate_patient_report_pdf`: Background task assembling finalized diagnostic PDF reports with embedded cryptographic QR authentication seals (`https://verify.medlab.pk/report/{order_number}`).
   - `calculate_doctor_commission_task`: Triggered immediately upon invoice payment confirmation. Evaluates assigned commission rules (percentage vs. flat-fee per profile) and updates the doctor's outstanding balance ledger.
   - `send_notification_dispatch_task`: Asynchronous dispatcher for WhatsApp, SMS, and email patient report delivery.

3. **RESTful APIs & ViewSets (`core/views.py`, `core/serializers.py`, `core/urls.py`)**:
   - `/api/users/`: Staff, clinicians, and patient account management.
   - `/api/branches/`: Multi-branch network configuration.
   - `/api/departments/`, `/api/profiles/`, `/api/analytes/`: Full diagnostic catalog.
   - `/api/patients/`: Patient directory with fast search by phone, MRN, and CNIC.
   - `/api/orders/`: Diagnostic orders with custom `@action` `verify_order` that triggers Celery PDF generation.
   - `/api/specimens/` & `/api/results/`: Real-time technician worklists and analyte entry.
   - `/api/invoices/` & `/api/payments/`: POS multi-method payment capture (Cash, Card, JazzCash, EasyPaisa).
   - `/api/commissions/`: Doctor referral commission ledgers and bulk settlement batches.
   - `/api/shifts/`: Roster scheduling, bench assignments, and attendance logs.
   - `/api/qc-runs/`: Internal Quality Control Levey-Jennings logs and Westgard evaluations.
   - `/api/incidents/`: PHC MSDS adverse incident and CAPA resolution tracking.

---

### 3. Phase 4 Deliverables: Modern Clinical Web Frontend
* **Frontend Application (`frontend/`)**: React 18 + Vite + TailwindCSS + Lucide Icons + Nginx Docker packaging.
* **Implemented Workstations in UI (`frontend/src/App.jsx`)**:
  1. **Technician Worklist (Pages 22 & 23)**: Patient context header, real-time HL7 streaming indicators, automated CBC parameters with historical delta comparisons, and instant color flags.
  2. **Front Desk & POS (Pages 28 & 32)**: Patient intake, multi-method split payment modal (Cash + JazzCash QR), and automated token # P-042 generation.
  3. **Pathologist Verification Desk (Pages 49 & 50)**: Critical life-threatening triage alerts (Troponin-I 4.82 ng/mL), telephonic read-back confirmation logs, and digital cryptographic report release.
  4. **Levey-Jennings QC Monitor (Page 24)**: Target mean, standard deviation intervals ($\pm 1\sigma, \pm 2\sigma, \pm 3\sigma$), and continuous Westgard rule evaluation.
  5. **Doctor Referral Commission Ledger (Pages 13 & 14)**: Partner balance statements, accrued earnings, and 1-Link IBFT bank transfer batch execution.

---

### 4. Phase 5 Deliverables: Desktop Electron App & Windows Installer Setup
* **Electron Architecture (`frontend/electron/`)**:
  - `main.js`: Configures the secure medical workstation window (1400x900 resolution, custom frameless options, clean styling without browser toolbars).
  - `preload.js`: Secure context bridge exposing native workstation capabilities (`electronAPI.printReceipt` for thermal receipt printers and `electronAPI.scanBarcode` for USB/Bluetooth handheld barcode scanners).
  - `package.json` with `electron-builder` configuration:
    - Target: Windows NSIS installer (`.exe`)
    - Product Name: **MedLab LIMS Enterprise**
    - Executable outputs: Custom installation directory, desktop shortcut, and start menu shortcut creation.
* **Commands to Build Desktop App**:
  ```bash
  # Inside frontend directory:
  npm run electron:dev    # Launch local desktop app in development
  npm run electron:build  # Generate Windows Setup .exe in dist-electron/
  ```

---

### 5. Running the Complete System via Docker
From the project root (`D:\Lab software\`):
```bash
# 1. Start all backend and database containers
docker compose up -d --build

# 2. Verify all services are online
docker compose ps

# 3. Access the Web Application
# API Endpoints: http://localhost:8000/api/
# Django Admin: http://localhost:8000/admin/ (Credentials: admin / MedLab2026!)
# Frontend Client: http://localhost:5173
```

