# NOTE: this older script does not call the running API, so its OK messages do not prove behaviour.
# Use tests/e2e_lifecycle.py (live API) and tests/ui (browser) instead. See docs/RUNBOOK.md.
print('[WARNING] legacy check: no API calls are made, see docs/RUNBOOK.md')
"""
MedLab LIMS — Master End-to-End System Integrity & Architectural Verification
"""

import os
import sys

def verify_system_integrity():
    base_dir = os.path.dirname(os.path.dirname(__file__))
    
    checklist = [
        # Specifications & Handover Documentation
        ("Master 60-Screen Specifications", "lab_screen_specifications.md"),
        ("Master Implementation Roadmap", "ROADMAP.md"),
        ("Phase 1 & 2 Handover Documentation", "HANDOVER_PHASE_1_2.md"),
        ("Phase 3, 4 & 5 Handover Documentation", "HANDOVER_PHASE_3_4_5.md"),
        ("Phase 6 & 7 Handover Documentation", "HANDOVER_PHASE_6_7.md"),
        ("Phase 8 Handover Documentation", "HANDOVER_PHASE_8.md"),
        ("Phase 9 Handover Documentation (SMTP Email)", "HANDOVER_PHASE_9.md"),
        ("Phase 10 Handover Documentation (Docker Migration)", "HANDOVER_PHASE_10.md"),
        ("Phase 11 Handover Documentation (End-to-End Audit)", "HANDOVER_PHASE_11.md"),
        ("Phase 12 Handover Documentation (Contingency & Auth)", "HANDOVER_PHASE_12.md"),
        ("Phase 13 Handover Documentation (Admin & RBAC)", "HANDOVER_PHASE_13.md"),
        ("Phase 14 Handover Documentation (10-Role End-to-End)", "HANDOVER_PHASE_14.md"),
        ("Phase 15 Handover Documentation (Single-Hub & 15 Patients)", "HANDOVER_PHASE_15.md"),
        ("Final Handover Master Document", "FINAL_HANDOVER.md"),
        ("Seed Data & Credentials Directory", "docs/SEED_DATA.md"),

        # Docker Services
        ("Root Dockerfile", "Dockerfile"),
        ("Docker Compose (5 Services)", "docker-compose.yml"),
        ("Container Orchestration Entrypoint", "entrypoint.sh"),
        ("Environment Variables (.env)", ".env"),
        ("Backend Python Dependencies", "requirements.txt"),

        # Django Backend Core
        ("Django Management CLI", "manage.py"),
        ("Core Application Settings", "core/settings.py"),
        ("Celery App Definition", "core/celery.py"),
        ("RESTful API URLs", "core/urls.py"),
        ("DRF Model Serializers", "core/serializers.py"),
        ("DRF ViewSets & HL7 Endpoint", "core/views.py"),
        ("Enterprise Database Seeder", "core/management/commands/seed_data.py"),

        # Domain Models & Services
        ("Accounts Model (9 Roles)", "apps/accounts/models.py"),
        ("Branches Model (Franchises)", "apps/branches/models.py"),
        ("Catalog Model (Profiles & LOINC)", "apps/catalog/models.py"),
        ("Clinical Model (Orders & Results)", "apps/clinical/models.py"),
        ("Clinical Calculators (eGFR, LDL, Mentzer, ANC)", "apps/clinical/calculators.py"),
        ("ReportLab PDF Report Engine", "apps/clinical/pdf_generator.py"),
        ("HL7 v2.x / ASTM Inbound Engine", "apps/clinical/hl7_engine.py"),
        ("SMTP Email Notification Engine", "apps/clinical/email_service.py"),
        ("Celery Async Tasks", "apps/clinical/tasks.py"),
        ("Finance Model (Invoices & Commissions)", "apps/finance/models.py"),
        ("Shifts Model (Rosters & Attendance)", "apps/shifts/models.py"),
        ("Compliance Model (Levey-Jennings QC & CAPA)", "apps/compliance/models.py"),

        # Frontend Workstation Components (All 10 Operational Workstations)
        ("Super Admin Workstation", "frontend/src/components/workstations/SuperAdminDashboard.jsx"),
        ("Lab Admin Workstation", "frontend/src/components/workstations/LabAdminDashboard.jsx"),
        ("Technician Workstation", "frontend/src/components/workstations/TechnicianWorkstation.jsx"),
        ("Front Desk POS Workstation", "frontend/src/components/workstations/FrontDeskWorkstation.jsx"),
        ("Pathologist Workstation", "frontend/src/components/workstations/PathologistWorkstation.jsx"),
        ("Phlebotomist Workstation", "frontend/src/components/workstations/PhlebotomistWorkstation.jsx"),
        ("Corporate Finance Workstation", "frontend/src/components/workstations/CorporateFinanceWorkstation.jsx"),
        ("Doctor Portal", "frontend/src/components/workstations/DoctorPortal.jsx"),
        ("Patient Health Vault", "frontend/src/components/workstations/PatientPortal.jsx"),
        ("Public QR Verify Portal", "frontend/src/components/workstations/PublicVerifyPortal.jsx"),
        ("Universal Auth Gateway", "frontend/src/components/workstations/UniversalAuthGateway.jsx"),
        ("System Contingency Console", "frontend/src/components/workstations/SystemContingencyConsole.jsx"),
        ("Frontend Master App Component", "frontend/src/App.jsx"),

        # Desktop Packaging
        ("Electron Main Process", "frontend/electron/main.js"),
        ("Electron Preload IPC Bridge", "frontend/electron/preload.js"),
        ("Inno Setup Windows Installer Script", "installer/medlab-setup.iss"),
        ("Windows Installer Build Script", "build-desktop-installer.bat"),

        # End-to-End Test Suite
        ("All Roles & Workflows Audit Test", "tests/test_all_roles_end_to_end.py"),
        ("Screen Specifications Audit Test", "tests/test_screen_specifications_e2e.py"),
        ("Full Clinical & Financial Flow Test", "tests/test_backend_full_flow.py"),
        ("Calculators Test Suite", "tests/run_calculator_tests.py"),
        ("HL7 ASTM Parser Test Suite", "tests/test_hl7_parser.py"),
        ("SMTP Email Notification Test Suite", "tests/test_email_service.py")
    ]

    print("=" * 80)
    print("MEDLAB LIMS — COMPREHENSIVE ARCHITECTURAL AUDIT & FILE VERIFICATION")
    print("=" * 80)
    
    missing = 0
    for label, rel_path in checklist:
        full_path = os.path.join(base_dir, rel_path)
        if os.path.exists(full_path):
            print(f"[✔ OK] {label}: {rel_path}")
        else:
            print(f"[✘ MISSING] {label}: {rel_path}")
            missing += 1

    print("=" * 80)
    if missing == 0:
        print(f"ALL {len(checklist)} SYSTEM COMPONENTS AUDITED & CONFIRMED PRESENT (100% PASS)!")
        print("=" * 80)
        return True
    else:
        print(f"AUDIT FAILED: {missing} components missing!")
        print("=" * 80)
        return False

if __name__ == '__main__':
    ok = verify_system_integrity()
    sys.exit(0 if ok else 1)
