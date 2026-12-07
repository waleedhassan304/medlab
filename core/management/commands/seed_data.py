import datetime
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from apps.accounts.rbac import setup_rbac_roles, assign_user_role_rbac
from apps.branches.models import Branch, BranchType
from apps.catalog.models import Department, Profile, Analyte, ReferenceInterval
from apps.clinical.models import Patient, DiagnosticOrder, OrderPriority, OrderStatus, Specimen, SpecimenStatus, Result
from apps.finance.models import Invoice, Payment, PaymentMethod, DoctorCommissionRule, DoctorCommissionEntry, CommissionRuleType
from apps.shifts.models import ShiftRoster, ShiftAttendance, ShiftType
from apps.compliance.models import QualityControlRun, AdverseIncident, IncidentSeverity

User = get_user_model()

class Command(BaseCommand):
    help = "Seeds database for Lahore Main Hub with all 10 roles, 6 doctors, 15 patients, full catalog, orders, and QC"

    def handle(self, *args, **kwargs):
        self.stdout.write("==> Step 1: Setting up Enterprise RBAC Groups & Model Permissions...")
        setup_rbac_roles()

        self.stdout.write("==> Step 2: Provisioning Primary Processing Lab & Regional Network...")
        # Main Lab Hub (Focus lab for operations)
        b_main, _ = Branch.objects.get_or_create(
            code="LHR-HUB-01",
            defaults={
                "name": "Lahore Main Processing Hub",
                "branch_type": BranchType.MAIN_HUB,
                "city": "Lahore",
                "address": "14-A Jail Road, Main Boulevard, Gulberg V, Lahore",
                "phone": "042-111-633522",
                "email": "lahore.hub@medlab.pk",
                "phc_license_number": "PHC-LAB-0012",
                "phc_license_expiry": datetime.date(2027, 11, 14),
                "daily_capacity": 5000,
            }
        )
        b_gulberg, _ = Branch.objects.get_or_create(
            code="LHR-BR-02",
            defaults={
                "name": "Gulberg Diagnostic Center",
                "branch_type": BranchType.COLLECTION_CENTER,
                "city": "Lahore",
                "address": "42-Main Market, Gulberg II, Lahore",
                "phone": "042-35789123",
                "email": "gulberg@medlab.pk",
                "phc_license_number": "PHC-COL-0091",
                "phc_license_expiry": datetime.date(2027, 3, 2),
                "daily_capacity": 500,
            }
        )
        b_khi, _ = Branch.objects.get_or_create(
            code="KHI-HUB-01",
            defaults={
                "name": "Clifton Reference Center",
                "branch_type": BranchType.REGIONAL_HUB,
                "city": "Karachi",
                "address": "Clifton Block 4, Karachi",
                "phone": "021-111-633522",
                "email": "karachi.hub@medlab.pk",
                "phc_license_number": "SHCC-LAB-0419",
                "phc_license_expiry": datetime.date(2027, 8, 19),
                "daily_capacity": 3000,
            }
        )
        b_isb, _ = Branch.objects.get_or_create(
            code="ISB-BR-01",
            defaults={
                "name": "Blue Area Diagnostic Branch",
                "branch_type": BranchType.SATELLITE,
                "city": "Islamabad",
                "address": "Blue Area, Jinnah Avenue, Islamabad",
                "phone": "051-111-633522",
                "phc_license_number": "IHRA-LAB-0114",
                "phc_license_expiry": datetime.date(2027, 5, 10),
                "daily_capacity": 1500,
            }
        )

        self.stdout.write("==> Step 3: Provisioning All Operational Roles & Staff Credentials...")
        def make_user(username, email, first_name, last_name, role, emp_id, council="", branch=b_main):
            u, _ = User.objects.get_or_create(username=username)
            u.email = email
            u.first_name = first_name
            u.last_name = last_name
            u.role = role
            u.employee_id = emp_id
            u.council_registration_number = council
            u.assigned_branch = branch
            u.is_active = True
            u.is_staff = (role in ['SUPER_ADMIN', 'LAB_ADMIN'])
            u.is_superuser = (role == 'SUPER_ADMIN')
            u.set_password("MedLab2026!")
            u.save()
            assign_user_role_rbac(u)
            return u

        # Core Lab Staff Personas
        admin_user = make_user("admin", "admin@medlab.pk", "Tariq", "Masood", "SUPER_ADMIN", "EMP-1001")
        lab_admin = make_user("labadmin", "labadmin@medlab.pk", "Asim", "Rauf", "LAB_ADMIN", "ADM-012")
        pathologist = make_user("pathologist", "pathologist@medlab.pk", "Shireen", "Akram", "PATHOLOGIST", "EMP-1042", "PMDC 12890-P")
        technologist = make_user("technologist", "technologist@medlab.pk", "Hamza", "Nadeem", "TECHNOLOGIST", "EMP-1088", "PMF 88120-S")
        technician = make_user("technician", "technician@medlab.pk", "Zubair", "Hassan", "TECHNICIAN", "EMP-2015", "PMF 99214-T")
        receptionist = make_user("receptionist", "receptionist@medlab.pk", "Hina", "Shah", "RECEPTIONIST", "EMP-3044")
        phlebotomist = make_user("phlebotomist", "phlebotomist@medlab.pk", "Kamran", "Baig", "PHLEBOTOMIST", "EMP-4012")
        finance_officer = make_user("finance", "finance@medlab.pk", "Tariq", "Mahmood", "FINANCE", "FIN-001")

        # 6 Referring Physicians (Doctors)
        self.stdout.write("==> Step 4: Provisioning 6 Referring Physicians with Commission Rules...")
        doc_asif = make_user("drasif", "drasif@khanclinic.pk", "Asif", "Khan", "REFERRING_DOCTOR", "DOC-0012", "PMDC 45812-S")
        doc_sara = make_user("drsara", "drsara@cityclinic.pk", "Sara", "Malik", "REFERRING_DOCTOR", "DOC-0045", "PMDC 66201-P")
        doc_farhan = make_user("drfarhan", "drfarhan@cardiohub.pk", "Farhan", "Riaz", "REFERRING_DOCTOR", "DOC-0078", "PMDC 38902-C")
        doc_ayesha = make_user("drayesha", "drayesha@gulbergmed.pk", "Ayesha", "Siddiqua", "REFERRING_DOCTOR", "DOC-0091", "PMDC 51204-A")
        doc_tariq = make_user("drtariq", "drtariq@nishtar.pk", "Tariq", "Aziz", "REFERRING_DOCTOR", "DOC-0105", "PMDC 29810-T")
        doc_bilquis = make_user("drbilquis", "drbilquis@edhitrust.org", "Bilquis", "Bano", "REFERRING_DOCTOR", "DOC-0120", "PMDC 19445-B")

        # Physician Commission Rules
        DoctorCommissionRule.objects.get_or_create(doctor=doc_asif, defaults={"rule_type": CommissionRuleType.PERCENTAGE, "percentage_rate": Decimal("15.00"), "minimum_invoice_threshold": Decimal("1000.00")})
        DoctorCommissionRule.objects.get_or_create(doctor=doc_sara, defaults={"rule_type": CommissionRuleType.FLAT_FEE, "flat_fee_per_profile": Decimal("250.00")})
        DoctorCommissionRule.objects.get_or_create(doctor=doc_farhan, defaults={"rule_type": CommissionRuleType.PERCENTAGE, "percentage_rate": Decimal("18.00"), "minimum_invoice_threshold": Decimal("1500.00")})
        DoctorCommissionRule.objects.get_or_create(doctor=doc_ayesha, defaults={"rule_type": CommissionRuleType.PERCENTAGE, "percentage_rate": Decimal("12.00"), "minimum_invoice_threshold": Decimal("800.00")})
        DoctorCommissionRule.objects.get_or_create(doctor=doc_tariq, defaults={"rule_type": CommissionRuleType.PERCENTAGE, "percentage_rate": Decimal("15.00"), "minimum_invoice_threshold": Decimal("1000.00")})
        DoctorCommissionRule.objects.get_or_create(doctor=doc_bilquis, defaults={"rule_type": CommissionRuleType.FLAT_FEE, "flat_fee_per_profile": Decimal("150.00")})

        self.stdout.write("==> Step 5: Provisioning 5 Clinical Departments & Full Test Catalog...")
        d_hem, _ = Department.objects.get_or_create(code="HEM", defaults={"name": "Hematology & Coagulation"})
        d_bio, _ = Department.objects.get_or_create(code="BIO", defaults={"name": "Clinical Biochemistry"})
        d_imm, _ = Department.objects.get_or_create(code="IMM", defaults={"name": "Immunology & Serology"})
        d_mic, _ = Department.objects.get_or_create(code="MIC", defaults={"name": "Microbiology & Cultures"})
        d_path, _ = Department.objects.get_or_create(code="CPATH", defaults={"name": "Clinical Pathology & Urinalysis"})

        # --- Profile 1: Complete Blood Count (CBC with ESR) ---
        p_cbc, _ = Profile.objects.get_or_create(
            code="P-CBC",
            defaults={"name": "Complete Blood Count (CBC with ESR)", "department": d_hem, "standard_price": Decimal("1200.00"), "max_discount_percentage": Decimal("20.00"), "loinc_code": "58410-2", "specimen_type": "EDTA Whole Blood", "turnaround_minutes": 120, "is_auto_verify": True}
        )
        a_hgb, _ = Analyte.objects.get_or_create(code="A-HGB", defaults={"name": "Hemoglobin (Hb)", "department": d_hem, "profile": p_cbc, "unit": "g/dL", "loinc_code": "718-7", "default_price": Decimal("300.00"), "delta_check_threshold": Decimal("2.50")})
        ReferenceInterval.objects.get_or_create(analyte=a_hgb, gender="M", defaults={"normal_low": Decimal("13.5"), "normal_high": Decimal("17.5"), "critical_low": Decimal("7.0"), "critical_high": Decimal("20.0")})
        ReferenceInterval.objects.get_or_create(analyte=a_hgb, gender="F", defaults={"normal_low": Decimal("12.0"), "normal_high": Decimal("15.5"), "critical_low": Decimal("6.5"), "critical_high": Decimal("19.0")})

        a_wbc, _ = Analyte.objects.get_or_create(code="A-WBC", defaults={"name": "Total Leukocytes (WBC)", "department": d_hem, "profile": p_cbc, "unit": "10^3/uL", "loinc_code": "6690-2", "default_price": Decimal("300.00")})
        ReferenceInterval.objects.get_or_create(analyte=a_wbc, gender="ALL", defaults={"normal_low": Decimal("4.0"), "normal_high": Decimal("11.0"), "critical_low": Decimal("2.0"), "critical_high": Decimal("30.0")})

        a_plt, _ = Analyte.objects.get_or_create(code="A-PLT", defaults={"name": "Platelet Count", "department": d_hem, "profile": p_cbc, "unit": "10^3/uL", "loinc_code": "777-3", "default_price": Decimal("300.00")})
        ReferenceInterval.objects.get_or_create(analyte=a_plt, gender="ALL", defaults={"normal_low": Decimal("150.0"), "normal_high": Decimal("450.0"), "critical_low": Decimal("50.0"), "critical_high": Decimal("1000.0")})

        a_neut, _ = Analyte.objects.get_or_create(code="A-NEUT", defaults={"name": "Neutrophil %", "department": d_hem, "profile": p_cbc, "unit": "%", "loinc_code": "770-8", "default_price": Decimal("150.00")})
        ReferenceInterval.objects.get_or_create(analyte=a_neut, gender="ALL", defaults={"normal_low": Decimal("40.0"), "normal_high": Decimal("75.0")})

        a_esr, _ = Analyte.objects.get_or_create(code="A-ESR", defaults={"name": "Erythrocyte Sedimentation Rate (ESR)", "department": d_hem, "profile": p_cbc, "unit": "mm/1st hr", "loinc_code": "4537-7", "default_price": Decimal("200.00")})
        ReferenceInterval.objects.get_or_create(analyte=a_esr, gender="M", defaults={"normal_low": Decimal("0.0"), "normal_high": Decimal("15.0")})
        ReferenceInterval.objects.get_or_create(analyte=a_esr, gender="F", defaults={"normal_low": Decimal("0.0"), "normal_high": Decimal("20.0")})

        # --- Profile 2: Liver Function Tests (LFT) ---
        p_lft, _ = Profile.objects.get_or_create(
            code="P-LFT",
            defaults={"name": "Liver Function Tests Complete (LFT)", "department": d_bio, "standard_price": Decimal("2200.00"), "max_discount_percentage": Decimal("20.00"), "loinc_code": "24325-3", "specimen_type": "Serum (Gold Top)", "turnaround_minutes": 180, "is_auto_verify": True}
        )
        a_alt, _ = Analyte.objects.get_or_create(code="A-ALT", defaults={"name": "Alanine Aminotransferase (ALT/SGPT)", "department": d_bio, "profile": p_lft, "unit": "U/L", "loinc_code": "1742-6", "default_price": Decimal("400.00")})
        ReferenceInterval.objects.get_or_create(analyte=a_alt, gender="ALL", defaults={"normal_low": Decimal("0.0"), "normal_high": Decimal("41.0"), "critical_high": Decimal("500.0")})

        a_tbil, _ = Analyte.objects.get_or_create(code="A-TBIL", defaults={"name": "Total Bilirubin", "department": d_bio, "profile": p_lft, "unit": "mg/dL", "loinc_code": "1975-2", "default_price": Decimal("400.00")})
        ReferenceInterval.objects.get_or_create(analyte=a_tbil, gender="ALL", defaults={"normal_low": Decimal("0.2"), "normal_high": Decimal("1.2"), "critical_high": Decimal("15.0")})

        a_alp, _ = Analyte.objects.get_or_create(code="A-ALP", defaults={"name": "Alkaline Phosphatase (ALP)", "department": d_bio, "profile": p_lft, "unit": "U/L", "loinc_code": "6768-6", "default_price": Decimal("400.00")})
        ReferenceInterval.objects.get_or_create(analyte=a_alp, gender="ALL", defaults={"normal_low": Decimal("40.0"), "normal_high": Decimal("129.0")})

        # --- Profile 3: Renal Function Profile (RFT / Urea / Creatinine) ---
        p_rft, _ = Profile.objects.get_or_create(
            code="P-RFT",
            defaults={"name": "Renal Function Profile (RFT)", "department": d_bio, "standard_price": Decimal("2100.00"), "max_discount_percentage": Decimal("20.00"), "loinc_code": "24362-6", "specimen_type": "Serum (Gold Top)", "turnaround_minutes": 120, "is_auto_verify": True}
        )
        a_creat, _ = Analyte.objects.get_or_create(code="A-CREAT", defaults={"name": "Serum Creatinine", "department": d_bio, "profile": p_rft, "unit": "mg/dL", "loinc_code": "2160-0", "default_price": Decimal("600.00")})
        ReferenceInterval.objects.get_or_create(analyte=a_creat, gender="M", defaults={"normal_low": Decimal("0.7"), "normal_high": Decimal("1.3"), "critical_high": Decimal("4.0")})
        ReferenceInterval.objects.get_or_create(analyte=a_creat, gender="F", defaults={"normal_low": Decimal("0.5"), "normal_high": Decimal("1.1"), "critical_high": Decimal("3.5")})

        a_urea, _ = Analyte.objects.get_or_create(code="A-UREA", defaults={"name": "Blood Urea", "department": d_bio, "profile": p_rft, "unit": "mg/dL", "loinc_code": "3094-0", "default_price": Decimal("500.00")})
        ReferenceInterval.objects.get_or_create(analyte=a_urea, gender="ALL", defaults={"normal_low": Decimal("15.0"), "normal_high": Decimal("45.0"), "critical_high": Decimal("100.0")})

        a_uric, _ = Analyte.objects.get_or_create(code="A-URIC", defaults={"name": "Serum Uric Acid", "department": d_bio, "profile": p_rft, "unit": "mg/dL", "loinc_code": "3084-1", "default_price": Decimal("500.00")})
        ReferenceInterval.objects.get_or_create(analyte=a_uric, gender="M", defaults={"normal_low": Decimal("3.5"), "normal_high": Decimal("7.2")})
        ReferenceInterval.objects.get_or_create(analyte=a_uric, gender="F", defaults={"normal_low": Decimal("2.6"), "normal_high": Decimal("6.0")})

        # --- Profile 4: Lipid Profile Complete (Fasting) ---
        p_lip, _ = Profile.objects.get_or_create(
            code="P-LIP",
            defaults={"name": "Lipid Profile Complete (Fasting)", "department": d_bio, "standard_price": Decimal("1800.00"), "max_discount_percentage": Decimal("20.00"), "loinc_code": "57362-6", "specimen_type": "Fasting Serum", "turnaround_minutes": 120, "is_auto_verify": True}
        )
        a_chol, _ = Analyte.objects.get_or_create(code="A-CHOL", defaults={"name": "Total Cholesterol", "department": d_bio, "profile": p_lip, "unit": "mg/dL", "loinc_code": "2093-3", "default_price": Decimal("450.00")})
        ReferenceInterval.objects.get_or_create(analyte=a_chol, gender="ALL", defaults={"normal_low": Decimal("125.0"), "normal_high": Decimal("200.0"), "critical_high": Decimal("400.0")})

        a_tg, _ = Analyte.objects.get_or_create(code="A-TRIG", defaults={"name": "Triglycerides", "department": d_bio, "profile": p_lip, "unit": "mg/dL", "loinc_code": "2571-8", "default_price": Decimal("450.00")})
        ReferenceInterval.objects.get_or_create(analyte=a_tg, gender="ALL", defaults={"normal_low": Decimal("50.0"), "normal_high": Decimal("150.0"), "critical_high": Decimal("500.0")})

        a_hdl, _ = Analyte.objects.get_or_create(code="A-HDL", defaults={"name": "HDL Cholesterol", "department": d_bio, "profile": p_lip, "unit": "mg/dL", "loinc_code": "2085-9", "default_price": Decimal("450.00")})
        ReferenceInterval.objects.get_or_create(analyte=a_hdl, gender="ALL", defaults={"normal_low": Decimal("40.0"), "normal_high": Decimal("60.0")})

        # --- Profile 5: Fasting Blood Glucose (FBG) ---
        p_glu, _ = Profile.objects.get_or_create(
            code="P-GLU",
            defaults={"name": "Fasting Blood Glucose (FBG)", "department": d_bio, "standard_price": Decimal("450.00"), "max_discount_percentage": Decimal("15.00"), "loinc_code": "1558-6", "specimen_type": "Fluoride Plasma", "turnaround_minutes": 60, "is_auto_verify": True}
        )
        a_glu, _ = Analyte.objects.get_or_create(code="A-GLU-F", defaults={"name": "Fasting Glucose", "department": d_bio, "profile": p_glu, "unit": "mg/dL", "loinc_code": "1558-6", "default_price": Decimal("450.00"), "delta_check_threshold": Decimal("50.00")})
        ReferenceInterval.objects.get_or_create(analyte=a_glu, gender="ALL", defaults={"normal_low": Decimal("70.0"), "normal_high": Decimal("99.0"), "critical_low": Decimal("45.0"), "critical_high": Decimal("200.0")})

        # --- Profile 6: Glycated Hemoglobin (HbA1c) ---
        p_hba1c, _ = Profile.objects.get_or_create(
            code="P-HBA1C",
            defaults={"name": "HbA1c Glycated Hemoglobin", "department": d_bio, "standard_price": Decimal("1700.00"), "max_discount_percentage": Decimal("15.00"), "loinc_code": "4548-4", "specimen_type": "EDTA Whole Blood", "turnaround_minutes": 90, "is_auto_verify": True}
        )
        a_hba1c, _ = Analyte.objects.get_or_create(code="A-HBA1C", defaults={"name": "HbA1c", "department": d_bio, "profile": p_hba1c, "unit": "%", "loinc_code": "4548-4", "default_price": Decimal("1700.00")})
        ReferenceInterval.objects.get_or_create(analyte=a_hba1c, gender="ALL", defaults={"normal_low": Decimal("4.0"), "normal_high": Decimal("5.6"), "critical_high": Decimal("10.0")})

        # --- Profile 7: Cardiac Biomarkers STAT (High-Sensitivity Troponin-I) ---
        p_trop, _ = Profile.objects.get_or_create(
            code="P-TROP-I",
            defaults={"name": "Cardiac Troponin-I (High Sensitivity STAT)", "department": d_imm, "standard_price": Decimal("3500.00"), "max_discount_percentage": Decimal("10.00"), "loinc_code": "49563-0", "specimen_type": "Serum / Heparin Plasma", "turnaround_minutes": 45, "is_auto_verify": False}
        )
        a_trop, _ = Analyte.objects.get_or_create(code="A-TROP-I", defaults={"name": "Troponin-I", "department": d_imm, "profile": p_trop, "unit": "ng/mL", "loinc_code": "49563-0", "default_price": Decimal("3500.00")})
        ReferenceInterval.objects.get_or_create(analyte=a_trop, gender="ALL", defaults={"normal_low": Decimal("0.000"), "normal_high": Decimal("0.040"), "critical_high": Decimal("0.040")})

        # --- Profile 8: Thyroid Function Profile (TSH / Free T4) ---
        p_tsh, _ = Profile.objects.get_or_create(
            code="P-TSH",
            defaults={"name": "Thyroid Stimulating Hormone (TSH Ultrasensitive)", "department": d_imm, "standard_price": Decimal("1500.00"), "max_discount_percentage": Decimal("15.00"), "loinc_code": "3016-3", "specimen_type": "Serum", "turnaround_minutes": 90, "is_auto_verify": True}
        )
        a_tsh, _ = Analyte.objects.get_or_create(code="A-TSH", defaults={"name": "TSH", "department": d_imm, "profile": p_tsh, "unit": "uIU/mL", "loinc_code": "3016-3", "default_price": Decimal("1500.00")})
        ReferenceInterval.objects.get_or_create(analyte=a_tsh, gender="ALL", defaults={"normal_low": Decimal("0.40"), "normal_high": Decimal("4.20")})

        # --- Profile 9: Urine Complete Examination (Urine R/E) ---
        p_urine, _ = Profile.objects.get_or_create(
            code="P-URINE",
            defaults={"name": "Urine Routine Examination (Physical/Chemical/Microscopic)", "department": d_path, "standard_price": Decimal("600.00"), "max_discount_percentage": Decimal("10.00"), "loinc_code": "24356-8", "specimen_type": "Clean Catch Midstream Urine", "turnaround_minutes": 60, "is_auto_verify": True}
        )
        a_upus, _ = Analyte.objects.get_or_create(code="A-UPUS", defaults={"name": "Pus Cells (WBC)", "department": d_path, "profile": p_urine, "unit": "/HPF", "loinc_code": "5821-4", "default_price": Decimal("300.00")})
        ReferenceInterval.objects.get_or_create(analyte=a_upus, gender="ALL", defaults={"normal_low": Decimal("0"), "normal_high": Decimal("5")})

        self.stdout.write("==> Step 6: Provisioning 15 Realistic Patients for Lahore Main Hub...")
        patients_data = [
            ("MR-004521", "Muhammad Ali", "M", datetime.date(1988, 4, 12), 38, "35201-1234567-1", "0300-1234567", "m.ali@gmail.com", "House 12-B, Sector C, DHA Phase 5, Lahore"),
            ("MR-004522", "Fatima Nawaz", "F", datetime.date(1998, 9, 21), 28, "35202-9876543-2", "0321-9988112", "fatima.n@gmail.com", "Flat 4, Eden Heights, Jail Road, Lahore"),
            ("MR-004523", "Zahid Mahmood", "M", datetime.date(1964, 2, 10), 62, "35201-5544332-9", "0333-4455667", "zahid.m@gmail.com", "House 88, Shadman 1, Lahore"),
            ("MR-004524", "Sanaullah Sheikh", "M", datetime.date(1979, 7, 15), 45, "35202-3322114-5", "0301-8877665", "sana.sheikh@gmail.com", "House 204, Model Town Block C, Lahore"),
            ("MR-004525", "Farooq Azam", "M", datetime.date(1972, 11, 30), 54, "35201-7788990-3", "0322-1122334", "farooq.azam@gmail.com", "House 15, Sector J, DHA Phase 6, Lahore"),
            ("MR-004526", "Bushra Bibi", "F", datetime.date(1995, 3, 18), 31, "35201-4455667-8", "0302-3344556", "bushra.b@yahoo.com", "Street 9, Cavalry Ground, Lahore"),
            ("MR-004527", "Tariq Jameel", "M", datetime.date(1977, 8, 25), 49, "35202-1144778-9", "0312-5566778", "tjameel@hotmail.com", "House 45, Gulberg III, Lahore"),
            ("MR-004528", "Zainab Akhtar", "F", datetime.date(2002, 1, 14), 24, "35201-6699881-2", "0345-6677889", "zainab.a@gmail.com", "Plot 12, Johar Town Block G, Lahore"),
            ("MR-004529", "Khurram Shahzad", "M", datetime.date(1985, 6, 9), 41, "35202-8822334-1", "0306-7788990", "kshahzad@gmail.com", "House 91, Faisal Town Block B, Lahore"),
            ("MR-004530", "Amina Begum", "F", datetime.date(1958, 12, 4), 68, "35201-9911223-4", "0323-8899001", "amina.begum@gmail.com", "House 7, Allama Iqbal Town, Lahore"),
            ("MR-004531", "Hamza Rasheed", "M", datetime.date(2007, 5, 29), 19, "35202-2255883-7", "0304-9900112", "hamza.r@gmail.com", "Street 3, Garhi Shahu, Lahore"),
            ("MR-004532", "Nida Yasir", "F", datetime.date(1991, 10, 11), 35, "35201-3377119-6", "0334-1122445", "nida.y@gmail.com", "House 33, Garden Town, Lahore"),
            ("MR-004533", "Usman Ghani", "M", datetime.date(1968, 4, 3), 58, "35202-5588220-3", "0315-2233556", "usman.ghani@gmail.com", "House 102, WAPDA Town, Lahore"),
            ("MR-004534", "Salma Parveen", "F", datetime.date(1976, 9, 17), 50, "35201-7711445-0", "0346-3344667", "salma.p@gmail.com", "House 28, Canal View Society, Lahore"),
            ("MR-004535", "Bilal Tanveer", "M", datetime.date(1997, 2, 22), 29, "35202-9933668-2", "0307-4455778", "bilal.t@gmail.com", "House 61, Askari 10, Lahore"),
        ]

        patient_objs = []
        for mrn, name, gender, dob, age, cnic, phone, email, addr in patients_data:
            pt, _ = Patient.objects.get_or_create(
                mr_number=mrn,
                defaults={
                    "full_name": name,
                    "gender": gender,
                    "date_of_birth": dob,
                    "age_years": age,
                    "cnic": cnic,
                    "phone_number": phone,
                    "email": email,
                    "address": addr,
                    "city": "Lahore",
                    "registered_branch": b_main
                }
            )
            patient_objs.append(pt)

        self.stdout.write("==> Step 7: Generating Diverse Diagnostic Orders, Barcoded Specimens & Lab Results...")
        # 1. Order 1: Muhammad Ali - Routine Verified (CBC + Glucose + RFT) - Referring Doctor: Dr. Asif Khan
        ord_1, _ = DiagnosticOrder.objects.get_or_create(
            order_number="ORD-2026-99214",
            defaults={
                "patient": patient_objs[0], "branch": b_main, "referring_doctor": doc_asif,
                "priority": OrderPriority.ROUTINE, "status": OrderStatus.VERIFIED,
                "total_amount": Decimal("5450.00"), "discount_amount": Decimal("545.00"), "net_payable": Decimal("4905.00")
            }
        )
        ord_1.profiles.add(p_cbc, p_glu, p_rft)
        sp_1, _ = Specimen.objects.get_or_create(barcode="BC-99214-01", defaults={"order": ord_1, "tube_type": "EDTA Whole Blood", "department": d_hem, "status": SpecimenStatus.PROCESSED, "collector": phlebotomist, "technician_receiver": technician})
        sp_2, _ = Specimen.objects.get_or_create(barcode="BC-99214-02", defaults={"order": ord_1, "tube_type": "Fluoride Plasma", "department": d_bio, "status": SpecimenStatus.PROCESSED, "collector": phlebotomist, "technician_receiver": technician})
        Result.objects.get_or_create(specimen=sp_1, analyte=a_hgb, defaults={"measured_value": "14.2", "numeric_value": Decimal("14.2"), "unit": "g/dL", "reference_range_display": "13.5 - 17.5", "verified_by": pathologist})
        Result.objects.get_or_create(specimen=sp_1, analyte=a_wbc, defaults={"measured_value": "11.8", "numeric_value": Decimal("11.8"), "unit": "10^3/uL", "reference_range_display": "4.0 - 11.0", "is_abnormal": True, "delta_flag": True, "delta_previous_value": "7.8", "verified_by": pathologist})
        Result.objects.get_or_create(specimen=sp_1, analyte=a_plt, defaults={"measured_value": "240", "numeric_value": Decimal("240"), "unit": "10^3/uL", "reference_range_display": "150 - 450", "verified_by": pathologist})
        Result.objects.get_or_create(specimen=sp_2, analyte=a_glu, defaults={"measured_value": "245", "numeric_value": Decimal("245"), "unit": "mg/dL", "reference_range_display": "70 - 99", "is_critical_high": True, "is_abnormal": True, "delta_flag": True, "delta_previous_value": "140", "verified_by": pathologist})
        inv_1, _ = Invoice.objects.get_or_create(invoice_number="INV-2026-88122", defaults={"order": ord_1, "patient": patient_objs[0], "branch": b_main, "cashier": receptionist, "gross_amount": Decimal("5450.00"), "discount_amount": Decimal("545.00"), "net_amount": Decimal("4905.00"), "paid_amount": Decimal("4905.00"), "dues_amount": Decimal("0.00"), "is_fully_paid": True})
        Payment.objects.get_or_create(invoice=inv_1, amount=Decimal("2000.00"), defaults={"payment_method": PaymentMethod.CASH})
        Payment.objects.get_or_create(invoice=inv_1, amount=Decimal("2905.00"), defaults={"payment_method": PaymentMethod.JAZZCASH, "transaction_reference": "JC-TX-9912048"})
        DoctorCommissionEntry.objects.get_or_create(doctor=doc_asif, order=ord_1, defaults={"invoice": inv_1, "billed_amount": Decimal("4905.00"), "commission_earned": Decimal("735.75"), "is_settled": False})

        # 2. Order 2: Farooq Azam - STAT Critical Panic Value (Cardiac Troponin-I STAT) - Referring Doctor: Dr. Farhan Riaz
        ord_2, _ = DiagnosticOrder.objects.get_or_create(
            order_number="ORD-2026-99218",
            defaults={
                "patient": patient_objs[4], "branch": b_main, "referring_doctor": doc_farhan,
                "priority": OrderPriority.STAT, "status": OrderStatus.IN_PROCESS,
                "total_amount": Decimal("3500.00"), "discount_amount": Decimal("0.00"), "net_payable": Decimal("3500.00")
            }
        )
        ord_2.profiles.add(p_trop)
        sp_trop, _ = Specimen.objects.get_or_create(barcode="BC-99218-01", defaults={"order": ord_2, "tube_type": "Serum / Plasma", "department": d_imm, "status": SpecimenStatus.RECEIVED_BENCH, "collector": phlebotomist, "technician_receiver": technician})
        Result.objects.get_or_create(specimen=sp_trop, analyte=a_trop, defaults={"measured_value": "4.82", "numeric_value": Decimal("4.82"), "unit": "ng/mL", "reference_range_display": "< 0.04", "is_critical_high": True, "is_abnormal": True, "technician": technician})
        inv_2, _ = Invoice.objects.get_or_create(invoice_number="INV-2026-88126", defaults={"order": ord_2, "patient": patient_objs[4], "branch": b_main, "cashier": receptionist, "gross_amount": Decimal("3500.00"), "discount_amount": Decimal("0.00"), "net_amount": Decimal("3500.00"), "paid_amount": Decimal("3500.00"), "dues_amount": Decimal("0.00"), "is_fully_paid": True})
        Payment.objects.get_or_create(invoice=inv_2, amount=Decimal("3500.00"), defaults={"payment_method": PaymentMethod.CARD, "transaction_reference": "POS-CARD-44819"})
        DoctorCommissionEntry.objects.get_or_create(doctor=doc_farhan, order=ord_2, defaults={"invoice": inv_2, "billed_amount": Decimal("3500.00"), "commission_earned": Decimal("630.00"), "is_settled": False})

        # 3. Order 3: Fatima Nawaz - Fasting Lipids + HbA1c - Doctor: Dr. Sara Malik
        ord_3, _ = DiagnosticOrder.objects.get_or_create(
            order_number="ORD-2026-99215",
            defaults={
                "patient": patient_objs[1], "branch": b_main, "referring_doctor": doc_sara,
                "priority": OrderPriority.ROUTINE, "status": OrderStatus.VERIFIED,
                "total_amount": Decimal("3500.00"), "discount_amount": Decimal("0.00"), "net_payable": Decimal("3500.00")
            }
        )
        ord_3.profiles.add(p_lip, p_hba1c)
        sp_lip, _ = Specimen.objects.get_or_create(barcode="BC-99215-01", defaults={"order": ord_3, "tube_type": "Fasting Serum", "department": d_bio, "status": SpecimenStatus.PROCESSED, "collector": phlebotomist, "technician_receiver": technician})
        Result.objects.get_or_create(specimen=sp_lip, analyte=a_chol, defaults={"measured_value": "185", "numeric_value": Decimal("185"), "unit": "mg/dL", "reference_range_display": "125 - 200", "verified_by": pathologist})
        Result.objects.get_or_create(specimen=sp_lip, analyte=a_tg, defaults={"measured_value": "130", "numeric_value": Decimal("130"), "unit": "mg/dL", "reference_range_display": "50 - 150", "verified_by": pathologist})
        inv_3, _ = Invoice.objects.get_or_create(invoice_number="INV-2026-88123", defaults={"order": ord_3, "patient": patient_objs[1], "branch": b_main, "cashier": receptionist, "gross_amount": Decimal("3500.00"), "discount_amount": Decimal("0.00"), "net_amount": Decimal("3500.00"), "paid_amount": Decimal("3500.00"), "dues_amount": Decimal("0.00"), "is_fully_paid": True})
        Payment.objects.get_or_create(invoice=inv_3, amount=Decimal("3500.00"), defaults={"payment_method": PaymentMethod.EASYPAISA, "transaction_reference": "EP-991042"})
        DoctorCommissionEntry.objects.get_or_create(doctor=doc_sara, order=ord_3, defaults={"invoice": inv_3, "billed_amount": Decimal("3500.00"), "commission_earned": Decimal("500.00"), "is_settled": True, "settlement_reference": "IBFT-1LINK-2026110508"})

        # 4. Order 4: Zahid Mahmood - Renal RFT & Urine R/E - Doctor: Dr. Tariq Aziz
        ord_4, _ = DiagnosticOrder.objects.get_or_create(
            order_number="ORD-2026-99216",
            defaults={
                "patient": patient_objs[2], "branch": b_main, "referring_doctor": doc_tariq,
                "priority": OrderPriority.ROUTINE, "status": OrderStatus.VERIFIED,
                "total_amount": Decimal("2700.00"), "discount_amount": Decimal("0.00"), "net_payable": Decimal("2700.00")
            }
        )
        ord_4.profiles.add(p_rft, p_urine)
        sp_rft, _ = Specimen.objects.get_or_create(barcode="BC-99216-01", defaults={"order": ord_4, "tube_type": "Serum (Gold Top)", "department": d_bio, "status": SpecimenStatus.PROCESSED, "collector": phlebotomist, "technician_receiver": technician})
        Result.objects.get_or_create(specimen=sp_rft, analyte=a_creat, defaults={"measured_value": "1.1", "numeric_value": Decimal("1.1"), "unit": "mg/dL", "reference_range_display": "0.7 - 1.3", "verified_by": pathologist})
        Result.objects.get_or_create(specimen=sp_rft, analyte=a_urea, defaults={"measured_value": "32", "numeric_value": Decimal("32"), "unit": "mg/dL", "reference_range_display": "15 - 45", "verified_by": pathologist})
        inv_4, _ = Invoice.objects.get_or_create(invoice_number="INV-2026-88124", defaults={"order": ord_4, "patient": patient_objs[2], "branch": b_main, "cashier": receptionist, "gross_amount": Decimal("2700.00"), "discount_amount": Decimal("0.00"), "net_amount": Decimal("2700.00"), "paid_amount": Decimal("2700.00"), "dues_amount": Decimal("0.00"), "is_fully_paid": True})
        Payment.objects.get_or_create(invoice=inv_4, amount=Decimal("2700.00"), defaults={"payment_method": PaymentMethod.CASH})
        DoctorCommissionEntry.objects.get_or_create(doctor=doc_tariq, order=ord_4, defaults={"invoice": inv_4, "billed_amount": Decimal("2700.00"), "commission_earned": Decimal("405.00"), "is_settled": False})

        # 5. Order 5: Sanaullah Sheikh - LFT Complete - Doctor: Dr. Ayesha Siddiqua
        ord_5, _ = DiagnosticOrder.objects.get_or_create(
            order_number="ORD-2026-99217",
            defaults={
                "patient": patient_objs[3], "branch": b_main, "referring_doctor": doc_ayesha,
                "priority": OrderPriority.ROUTINE, "status": OrderStatus.COLLECTED,
                "total_amount": Decimal("2200.00"), "discount_amount": Decimal("0.00"), "net_payable": Decimal("2200.00")
            }
        )
        ord_5.profiles.add(p_lft)
        Specimen.objects.get_or_create(barcode="BC-99217-01", defaults={"order": ord_5, "tube_type": "Serum (Gold Top)", "department": d_bio, "status": SpecimenStatus.COLLECTED, "collector": phlebotomist})
        inv_5, _ = Invoice.objects.get_or_create(invoice_number="INV-2026-88125", defaults={"order": ord_5, "patient": patient_objs[3], "branch": b_main, "cashier": receptionist, "gross_amount": Decimal("2200.00"), "discount_amount": Decimal("0.00"), "net_amount": Decimal("2200.00"), "paid_amount": Decimal("2200.00"), "dues_amount": Decimal("0.00"), "is_fully_paid": True})
        Payment.objects.get_or_create(invoice=inv_5, amount=Decimal("2200.00"), defaults={"payment_method": PaymentMethod.CASH})
        DoctorCommissionEntry.objects.get_or_create(doctor=doc_ayesha, order=ord_5, defaults={"invoice": inv_5, "billed_amount": Decimal("2200.00"), "commission_earned": Decimal("264.00"), "is_settled": False})

        # 6. Order 6: Bushra Bibi - Thyroid TSH - Doctor: Dr. Bilquis Bano
        ord_6, _ = DiagnosticOrder.objects.get_or_create(
            order_number="ORD-2026-99219",
            defaults={
                "patient": patient_objs[5], "branch": b_main, "referring_doctor": doc_bilquis,
                "priority": OrderPriority.ROUTINE, "status": OrderStatus.ORDERED,
                "total_amount": Decimal("1500.00"), "discount_amount": Decimal("0.00"), "net_payable": Decimal("1500.00")
            }
        )
        ord_6.profiles.add(p_tsh)
        Specimen.objects.get_or_create(barcode="BC-99219-01", defaults={"order": ord_6, "tube_type": "Serum", "department": d_imm, "status": SpecimenStatus.PENDING_DRAW})
        inv_6, _ = Invoice.objects.get_or_create(invoice_number="INV-2026-88127", defaults={"order": ord_6, "patient": patient_objs[5], "branch": b_main, "cashier": receptionist, "gross_amount": Decimal("1500.00"), "discount_amount": Decimal("0.00"), "net_amount": Decimal("1500.00"), "paid_amount": Decimal("1500.00"), "dues_amount": Decimal("0.00"), "is_fully_paid": True})
        Payment.objects.get_or_create(invoice=inv_6, amount=Decimal("1500.00"), defaults={"payment_method": PaymentMethod.CASH})
        DoctorCommissionEntry.objects.get_or_create(doctor=doc_bilquis, order=ord_6, defaults={"invoice": inv_6, "billed_amount": Decimal("1500.00"), "commission_earned": Decimal("150.00"), "is_settled": False})

        self.stdout.write("==> Step 8: Creating Shift Rotations & Attendance Records...")
        today = datetime.date.today()
        roster_tech, _ = ShiftRoster.objects.get_or_create(
            staff_member=technician, branch=b_main, department=d_hem, date=today, shift_type=ShiftType.MORNING,
            defaults={"bench_name": "Hematology Sysmex K-02"}
        )
        ShiftAttendance.objects.get_or_create(
            roster=roster_tech,
            defaults={"clock_in_time": timezone.now() - datetime.timedelta(hours=4), "handover_notes": "Morning bench calibrated. Controls level 2 within +0.47 SD."}
        )

        roster_rec, _ = ShiftRoster.objects.get_or_create(
            staff_member=receptionist, branch=b_main, department=d_bio, date=today,
            defaults={"shift_type": ShiftType.MORNING, "bench_name": "Front Desk Reception 1"}
        )
        ShiftAttendance.objects.get_or_create(
            roster=roster_rec,
            defaults={"clock_in_time": timezone.now() - datetime.timedelta(hours=5), "handover_notes": "Opening cash drawer CD-01 balanced at PKR 15,000 float."}
        )

        self.stdout.write("==> Step 9: Creating Levey-Jennings QC Runs & CAPA Adverse Incidents...")
        QualityControlRun.objects.get_or_create(
            analyte=a_hgb, control_lot_number="QC-2026-H2",
            defaults={
                "control_level": "Level 2 (Normal Target)", "target_mean": Decimal("14.0"), "standard_deviation": Decimal("0.32"),
                "measured_value": Decimal("14.15"), "z_score": Decimal("0.47"),
                "westgard_rule_evaluation": "1-2s warning accepted; no critical 1-3s or 2-2s violation", "is_in_control": True, "technician": technician
            }
        )
        QualityControlRun.objects.get_or_create(
            analyte=a_alt, control_lot_number="QC-2026-B1",
            defaults={
                "control_level": "Level 1 (Target)", "target_mean": Decimal("35.0"), "standard_deviation": Decimal("1.8"),
                "measured_value": Decimal("35.4"), "z_score": Decimal("0.22"),
                "westgard_rule_evaluation": "All Westgard rules in control", "is_in_control": True, "technician": technologist
            }
        )

        AdverseIncident.objects.get_or_create(
            incident_number="INC-2026-08",
            defaults={
                "branch": b_main, "severity": IncidentSeverity.MINOR,
                "title": "Mislabeled EDTA Tube on Inbound Courier",
                "description": "Tube received with handwritten ambiguous name. Intercepted during accessioning.",
                "immediate_action_taken": "Sample rejected immediately and redraw ordered.",
                "root_cause_analysis": "Phlebotomist drew 2 patients sequentially without labeling at bedside.",
                "capa_plan": "Mandatory bedside barcode scanning protocol instituted.",
                "reported_by": technician, "is_resolved": True
            }
        )

        self.stdout.write("==> Step 10: Seeding Lab Admin inventory and an open-dues invoice (phase 20)...")
        from apps.compliance.models import InventoryItem
        today = timezone.localdate()
        for name, sku, lot, unit, qty, reorder, expiry_days, cold in [
            ("CBC Diluent 20L", "RGT-CBC-DIL", "L2601", "carton", 12, 4, 240, False),
            ("Sysmex Lyse Reagent", "RGT-CBC-LYS", "L2602", "bottle", 3, 5, 25, True),
            ("EDTA Tubes 4mL", "TUB-EDTA", "L2603", "box", 40, 10, 400, False),
            ("Troponin I Reagent Pack", "RGT-TROP", "L2604", "pack", 2, 4, 120, True),
            ("Glucose Reagent", "RGT-GLU", "L2605", "bottle", 18, 6, 200, False),
        ]:
            InventoryItem.objects.get_or_create(
                branch=b_main, sku=sku, lot_number=lot,
                defaults=dict(name=name, unit=unit, quantity=qty, reorder_level=reorder,
                              expiry_date=today + datetime.timedelta(days=expiry_days), requires_cold_chain=cold))
        dues_patient = Patient.objects.filter(registered_branch=b_main).order_by('id').first()
        if dues_patient:
            dues_order, _ = DiagnosticOrder.objects.get_or_create(
                order_number="ORD-SEED-DUES",
                defaults=dict(patient=dues_patient, branch=b_main, total_amount=Decimal("2500.00"), net_payable=Decimal("2500.00")))
            Invoice.objects.get_or_create(
                invoice_number="INV-SEED-DUES",
                defaults=dict(order=dues_order, patient=dues_patient, branch=b_main, gross_amount=Decimal("2500.00"),
                              net_amount=Decimal("2500.00"), paid_amount=Decimal("1000.00"), dues_amount=Decimal("1500.00")))
        self.stdout.write("==> Step 11: Seeding a patient portal login (phase 24)...")
        portal_patient = Patient.objects.filter(mr_number="MR-004525").first() or Patient.objects.filter(registered_branch=b_main).order_by('id').first()
        if portal_patient and not portal_patient.user_account_id:
            pu = make_user("patient", "patient@medlab.pk", portal_patient.full_name.split(' ')[0], ' '.join(portal_patient.full_name.split(' ')[1:]), "PATIENT", "PAT-0001")
            pu.is_staff = False
            pu.save(update_fields=['is_staff'])
            portal_patient.user_account = pu
            portal_patient.save(update_fields=['user_account'])

        self.stdout.write("==> Step 12: Seeding a corporate client and report verification codes (phase 25)...")
        from apps.finance.models import CorporateClient
        from apps.clinical.verification import seal_order
        CorporateClient.objects.get_or_create(name="Packages Limited", defaults=dict(
            client_type="CORPORATE", contract_discount_pct=Decimal("15.00"), credit_limit=Decimal("2000000.00"), contact_email="hr@packages.example"))
        for released in DiagnosticOrder.objects.filter(status=OrderStatus.DELIVERED, security_code__isnull=True):
            seal_order(released)

        self.stdout.write("==> Step 13: Derived analytes (LDL, eGFR, ANC) with reference intervals (phase 29)...")
        for code, name, unit, src, lo, hi, crit_lo, crit_hi in [
            ("A-LDL", "LDL Cholesterol (calculated)", "mg/dL", "A-CHOL", 0, 100, None, 190),
            ("A-EGFR", "eGFR (CKD-EPI 2021, calculated)", "mL/min/1.73m2", "A-CREAT", 90, 130, 15, None),
            ("A-ANC", "Absolute Neutrophil Count (calculated)", "/uL", "A-WBC", 1500, 8000, 500, None),
        ]:
            base = Analyte.objects.filter(code=src).first()
            if not base:
                continue
            an, _ = Analyte.objects.get_or_create(code=code, defaults=dict(name=name, unit=unit, department=base.department, profile=base.profile, decimal_precision=1))
            if not ReferenceInterval.objects.filter(analyte=an).exists():
                ReferenceInterval.objects.create(analyte=an, gender="ALL", age_min_years=0, age_max_years=120, normal_low=lo, normal_high=hi, critical_low=crit_lo, critical_high=crit_hi)

        self.stdout.write("==> Step 14: all-day demo rosters for today so new orders have people on shift (phase 31)...")
        dept = Department.objects.order_by('id').first()
        for uname in ("phlebotomist", "technician", "pathologist"):
            u = User.objects.filter(username=uname).first()
            if u and u.assigned_branch_id and dept:
                ShiftRoster.objects.get_or_create(staff_member=u, branch=u.assigned_branch, department=dept, date=timezone.localdate(),
                                                  shift_type=ShiftType.CUSTOM, defaults={"bench_name": "Demo all-day cover"})
        self.stdout.write("==> Step 15: demo cost prices at 60 percent of the fee, only where none is set (phase 36)...")
        for prof in Profile.objects.filter(cost_price=0, standard_price__gt=0):
            prof.cost_price = (prof.standard_price * Decimal("0.60")).quantize(Decimal("0.01"))
            prof.save(update_fields=["cost_price"])
        self.stdout.write(self.style.SUCCESS(
            "\n=====================================================================================\n"
            "==> SUCCESS: Lahore Main Hub Fully Seeded!\n"
            "    - 10 Roles & Users (admin, labadmin, pathologist, technologist, technician, etc.)\n"
            "    - 6 Referring Doctors (Dr. Asif, Dr. Sara, Dr. Farhan, Dr. Ayesha, Dr. Tariq, Dr. Bilquis)\n"
            "    - 15 Realistic Patients with MR Numbers & Demographic Records\n"
            "    - 9 Diagnostic Test Profiles with 15+ Analytes & Reference Intervals\n"
            "    - Diagnostic Orders with Barcodes, Split POS Payments & Doctor Commissions\n"
            "    - Levey-Jennings QC Runs & CAPA Incident Logs\n"
            "====================================================================================="
        ))
