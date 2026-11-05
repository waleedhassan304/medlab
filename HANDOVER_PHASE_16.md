# Phase 16 Handover: Front Desk Patient Intake, Dynamic Referring Doctor Management & Strict RBAC Tab Enforcement

## 1. Executive Summary
In Phase 16, the MedLab LIMS platform was upgraded to support full enterprise patient intake at the Front Desk workstation, dynamic referring physician management with PMDC registration and commission tracking, and strict frontend Role-Based Access Control (RBAC) navigation locking to prevent unauthorized tab access across roles.

All capabilities are 100% compliant with **`D:\Lab software\lab_screen_specifications.md`** (Pages 19-24, Pages 49-54, and Pages 55-60).

---

## 2. Key Changes & Implemented Features

### A. Patient Registration & Auto MRN Generation (`MR-XXXXXX`)
- **Backend Schema & Validation:**
  - `apps/clinical/models.py`: Made `Patient.mr_number` and `Patient.registered_branch` nullable and blankable with automated fallback to the primary branch (`LHR-HUB-01`).
  - `apps/clinical/models.py`: Added sequential `MR-XXXXXX` calculation in `Patient.save()`.
  - `core/serializers.py`: Updated `PatientSerializer` to mark `mr_number` and `registered_branch` as `required=False`.
- **Frontend Registration Form:**
  - Full demographic intake: Full Name, Father/Husband Name, Gender, Age, Phone Number, CNIC, Email, City, Address.
  - Immediate PostgreSQL persistence via `POST /api/patients/`.
  - Seamless transition: Clicking **"Save & Proceed to Order Intake"** immediately loads the new patient and selected referring physician into the POS cart.

### B. Referring Doctor Dropdown & Inline Registration
- **Backend Doctor API:**
  - `core/views.py`: Extended `UserViewSet` with `role` query param filtering (`/api/users/?role=REFERRING_DOCTOR`).
  - `core/views.py`: Added custom action `@action(detail=False, methods=['post']) def add_doctor(self, request)`:
    - Registers doctor with name, PMDC number, clinic name, phone, and email.
    - Creates corresponding `DoctorCommissionRule` (default 15% percentage commission, PKR 1,000 threshold).
    - Auto-generates unique login credentials (e.g. `dr_naveed`).
- **Frontend Dropdown & Modal Form:**
  - Built-in searchable dropdown showing all registered referring doctors with PMDC credentials.
  - Added option `+ Register New Doctor...` and toggle button `[+ Add New Referring Doctor]`.
  - Inline modal captures Doctor Full Name, PMDC number, Clinic name, Phone, and Commission rate.
  - Doctor automatically saves to database and selects for the patient intake without page reload.

### C. Live Test Catalog & Presets Cart
- **Test Catalog Integration:**
  - Connected live DRF endpoint `/api/profiles/` with DRF pagination unwrapping (`extractResults`).
  - Interactive test cards with search filter and toggle selection.
  - Quick 1-click Preset Packages:
    - `+ Routine` (CBC, Glucose Fasting, Urine Routine)
    - `+ Diabetic` (Glucose Fasting, HbA1c, Renal Function Test)
    - `+ Executive` (CBC, LFT, RFT, Lipid Profile, Glucose Fasting, HbA1c)
    - `+ Cardiac STAT` (Troponin-I STAT, Lipid Profile, CBC)

### D. Strict Role-Based Access Control (RBAC) Navigation
- **Frontend Tab Access Matrix:**
  - Enforced `ROLE_WORKSTATION_MAP` in `frontend/src/App.jsx`.
  - Front Desk Receptionists (`RECEPTIONIST`) only see and access:
    - `frontdesk` (Front Desk & POS Intake)
    - `patient` (Patient Vault & Reports)
    - `verify` (QR Report Authenticity)
  - Super Admin, Lab Admin, Technician, Pathologist, and Finance tabs are hidden and automatically redirected if manually accessed.
- **Dedicated Authentication Header & Sign Out:**
  - Top bar shows user avatar, full name, role badge, assigned branch, and dedicated **Sign Out** button.
  - Sidebar footer features live user status card with **Sign Out** action.

---

## 3. Verification & Live Execution Proof

| Test Suite / Operation | Command / Endpoint | Result |
| :--- | :--- | :--- |
| **All 62 System Components** | `python tests/run_e2e_verification.py` | **100% Passed** |
| **All 10 Roles End-to-End** | `python tests/test_all_roles_end_to_end.py` | **100% Passed** |
| **All 60 Screen Specifications** | `python tests/test_screen_specifications_e2e.py` | **100% Passed** |
| **Patient Registration** | `POST /api/patients/` | **201 Created** (`MR-000022`) |
| **Doctor Registration** | `POST /api/users/add_doctor/` | **201 Created** (`Dr. Naveed Akhtar`, `PMDC 77890-S`) |
| **Order & POS Generation** | `POST /api/orders/create_order_with_billing/` | **201 Created** (`ORD-2026-10010`, `INV-2026-9010`, `BC-10010-01`) |
| **Doctor Commission Engine** | `DoctorCommissionEntry.objects.filter(...)` | **PKR 330.00 accrued (15% of PKR 2,200.00)** |

---

## 4. Instructions for Accessing Updated Frontend
1. Open your browser at **`http://localhost:3000/`**.
2. Press **`Ctrl + F5`** (or **`Ctrl + Shift + R`**) to force-refresh the browser cache and load the latest bundle.
3. Sign in as Front Desk Receptionist (`receptionist` / `MedLab2026!`) or use the 1-Click Role Login.
4. Verify:
   - Only Front Desk, Patient Vault, and QR Verify tabs are visible in the sidebar.
   - In Tab 2 ("Register Brand New Patient"), select an existing doctor or click `+ Add New Referring Doctor`.
   - Register patient; proceed to Tab 1 (POS Intake); add tests; click **Generate Order & Issue Token**.

