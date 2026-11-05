# PHASE 1 & PHASE 2 HANDOVER DOCUMENTATION
## MedLab LIMS: Project Architecture, Docker Infrastructure & Core Data Models

---

### 1. Executive Summary & Deliverables
The project has been organized with **Docker files at the project root**:
* **`Dockerfile`** (Root): Multi-stage container packaging Python 3.12, system dependencies for PostgreSQL (`libpq-dev`), compilation tools (`build-essential`), networking tools (`netcat-traditional`), and backend requirements.
* **`entrypoint.sh`** (Root): Container lifecycle orchestrator that polls PostgreSQL and Redis health, runs automatic schema migrations (`python manage.py migrate`), and triggers automatic seed data population.
* **`docker-compose.yml`** (Root): Fully coordinated multi-service orchestrator managing:
  1. **`db`**: PostgreSQL 16 on port `5432` with persistent Docker volume `postgres_data`.
  2. **`redis`**: Redis 7 Alpine on port `6379` with persistent volume `redis_data` acting as cache and Celery message broker.
  3. **`web`**: Django 5.x REST framework application server on port `8000`.
  4. **`celery_worker`**: Asynchronous worker processing background PDF generation, SMS/WhatsApp triggers, and commission calculations.
  5. **`celery_beat`**: Scheduled worker managing recurring tasks (daily shift archiving, calibration locks, periodic reports).
* **`.env`** (Root): Centralized environment configuration for PostgreSQL credentials, Django secret keys, Redis hosts, and allowed domains.
* **`requirements.txt`** (Root): Python dependencies (Django, DRF, Celery, Redis, Psycopg2, ReportLab, QRCode, Pillow, etc.).

---

### 2. Implemented Data Models & Taxonomies
The core database models match the 60-screen requirements:

| App | Key Models | Functionality |
| :--- | :--- | :--- |
| **`accounts`** | `User` | Custom user model supporting 9 distinct roles (`SUPER_ADMIN`, `LAB_ADMIN`, `PATHOLOGIST`, `TECHNOLOGIST`, `TECHNICIAN`, `RECEPTIONIST`, `PHLEBOTOMIST`, `REFERRING_DOCTOR`, `PATIENT`), CNIC, council registration, and digital signature uploads. |
| **`branches`** | `Branch` | Multi-branch franchise hierarchy (`MAIN_HUB`, `REGIONAL_HUB`, `SATELLITE`, `COLLECTION_CENTER`), PHC licensing, and capacities. |
| **`catalog`** | `Department`, `Profile`, `Analyte`, `ReferenceInterval` | Hierarchical test taxonomy, LOINC codes, stratified normal and critical intervals (age/gender), and delta-check thresholds. |
| **`clinical`** | `Patient`, `DiagnosticOrder`, `Specimen`, `Result` | Patient demographics (MRN, CNIC), accessioning barcodes, tube statuses, analyte observations, delta flags, and pathologist verifications. |
| **`finance`** | `Invoice`, `Payment`, `DoctorCommissionRule`, `DoctorCommissionEntry` | POS multi-method checkout (Cash, Card, JazzCash, EasyPaisa), dues tracking, commission engines (%, flat fee), and settlement ledgers. |
| **`shifts`** | `ShiftRoster`, `ShiftAttendance` | Scheduling rotations (Morning, Evening, Night), clock-in/out records, and technician handover notes. |
| **`compliance`** | `QualityControlRun`, `AdverseIncident` | Internal Quality Control (IQC) Levey-Jennings logs, Westgard evaluations ($1_{2s}, 1_{3s}$), and PHC MSDS incident/CAPA tracking. |

---

### 3. Comprehensive Seed Data Engine
A dedicated Django management command has been created at `core/management/commands/seed_data.py`:
* **Command:** `python manage.py seed_data`
* **Populated Records:**
  * 3 Diagnostic Branches (`LHR-HUB-01`, `LHR-BR-02`, `KHI-HUB-01`).
  * 9 Users covering all operational roles with default passwords (`MedLab2026!`).
  * 5 Clinical Departments (Hematology, Biochemistry, Immunology, Microbiology, Clinical Pathology).
  * Standard Diagnostic Profiles (CBC, LFT, Lipid) with full analyte sets and stratified reference ranges.
  * Verified sample patients (`Muhammad Ali`, `Fatima Nawaz`) with diagnostic orders, specimens, verified test results, and invoices.
  * Active Doctor Commission Rules and recorded commission revenue shares for `Dr. Asif Khan` and `Dr. Sara Malik`.
  * Morning shift roster, attendance records, Levey-Jennings QC runs, and logged adverse incident records.

---

### 4. How to Run via Docker
Once Docker Desktop is active on the host machine:
```bash
# 1. Build and launch all services in detached mode
docker compose up -d --build

# 2. View live logs of web and celery services
docker compose logs -f web celery_worker

# 3. Verify services are running
docker compose ps

# 4. Open the Web Application
# Backend API & Admin: http://localhost:8000/admin/
# Default Admin Login: admin / MedLab2026!
```

---

### 5. Next Immediate Phase: Phase 3
* **Phase 3 Focus:**
  * Building REST API ViewSets and Routers for all endpoints.
  * Implementing Clinical Calculators (eGFR, LDL Friedewald, Mentzer Index).
  * Integrating Celery Tasks for asynchronous PDF generation and QR report stamping.

