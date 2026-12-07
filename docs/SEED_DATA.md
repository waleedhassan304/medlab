# MEDLAB LIMS — SEED DATA DICTIONARY & CREDENTIALS DIRECTORY

> [!IMPORTANT]
> **MASTER SPECIFICATIONS REFERENCE:**
> The complete system blueprint, 60-screen architecture, user workflows, and database entity relationships are documented in:
> `D:\Lab software\lab_screen_specifications.md`

---

## 1. Global Authentication Standard
All pre-seeded operational staff, system administrators, and referring physicians share the uniform initial development and testing password:

```text
MedLab2026!
```

---

## 2. Operational Roles, User Accounts & Passwords

### 2.1 Laboratory Staff & Administrative Accounts
| Role | Username | Password | Full Name | Employee ID | Professional License | Email Address | Assigned Facility |
|---|---|---|---|---|---|---|---|
| **Super Administrator** | `admin` | `MedLab2026!` | Tariq Masood | `EMP-1001` | Executive Overseer | `admin@medlab.pk` | Lahore Main Hub (`LHR-HUB-01`) |
| **Lab Administrator** | `labadmin` | `MedLab2026!` | Asim Rauf | `ADM-012` | Operations Director | `labadmin@medlab.pk` | Lahore Main Hub (`LHR-HUB-01`) |
| **Consultant Pathologist** | `pathologist` | `MedLab2026!` | Dr. Shireen Akram | `EMP-1042` | PMDC `12890-P` | `pathologist@medlab.pk` | Lahore Main Hub (`LHR-HUB-01`) |
| **Medical Technologist** | `technologist` | `MedLab2026!` | Hamza Nadeem | `EMP-1088` | PMF `88120-S` | `technologist@medlab.pk` | Lahore Main Hub (`LHR-HUB-01`) |
| **Laboratory Technician** | `technician` | `MedLab2026!` | Zubair Hassan | `EMP-2015` | PMF `99214-T` | `technician@medlab.pk` | Lahore Main Hub (`LHR-HUB-01`) |
| **Front Desk Receptionist** | `receptionist` | `MedLab2026!` | Hina Shah | `EMP-3044` | Desk Supervisor | `receptionist@medlab.pk` | Lahore Main Hub (`LHR-HUB-01`) |
| **Phlebotomist (Mobile/Field)** | `phlebotomist` | `MedLab2026!` | Kamran Baig | `EMP-4012` | Certified Phlebotomist | `phlebotomist@medlab.pk` | Lahore Main Hub (`LHR-HUB-01`) |
| **Corporate Finance Officer** | `finance` | `MedLab2026!` | Tariq Mahmood | `FIN-001` | Financial Controller | `finance@medlab.pk` | Lahore Main Hub (`LHR-HUB-01`) |

---

### 2.2 Referring Physicians (Doctors) & Commission Rules
| Doctor Username | Password | Full Name | PMDC Registration | Clinic / Hospital Affiliation | Commission Model | Commission Parameters |
|---|---|---|---|---|---|---|
| `drasif` | `MedLab2026!` | Dr. Asif Khan | PMDC `45812-S` | Khan Clinic & Medical Center | **Percentage** | 15.0% (Min Invoice: PKR 1,000) |
| `drsara` | `MedLab2026!` | Dr. Sara Malik | PMDC `66201-P` | City Health Clinic | **Flat Fee** | PKR 250.00 per profile |
| `drfarhan` | `MedLab2026!` | Dr. Farhan Riaz | PMDC `38902-C` | CardioCare Diagnostic Center | **Percentage** | 18.0% (Min Invoice: PKR 1,500) |
| `drayesha` | `MedLab2026!` | Dr. Ayesha Siddiqua | PMDC `51204-A` | Gulberg Medical Associates | **Percentage** | 12.0% (Min Invoice: PKR 800) |
| `drtariq` | `MedLab2026!` | Dr. Tariq Aziz | PMDC `29810-T` | Nishtar Clinical Consultants | **Percentage** | 15.0% (Min Invoice: PKR 1,000) |
| `drbilquis` | `MedLab2026!` | Dr. Bilquis Bano | PMDC `19445-B` | Edhi Trust Medical Clinic | **Flat Fee** | PKR 150.00 per profile |

---

## 3. Laboratory Branches & Processing Facilities

| Facility Code | Facility Name | Facility Type | City | Physical Address | Official Contact | License Number | Capacity |
|---|---|---|---|---|---|---|---|
| `LHR-HUB-01` | **Lahore Main Processing Hub** | Main Hub | Lahore | 14-A Jail Road, Gulberg V, Lahore | 042-111-633522 | PHC-LAB-0012 | 5,000 tubes/day |
| `LHR-BR-02` | **Gulberg Diagnostic Center** | Collection Center | Lahore | 42-Main Market, Gulberg II, Lahore | 042-35789123 | PHC-COL-0091 | 500 tubes/day |
| `KHI-HUB-01` | **Clifton Reference Center** | Regional Hub | Karachi | Clifton Block 4, Karachi | 021-111-633522 | SHCC-LAB-0419 | 3,000 tubes/day |
| `ISB-BR-01` | **Blue Area Diagnostic Branch** | Satellite Lab | Islamabad | Blue Area, Jinnah Avenue, Islamabad | 051-111-633522 | IHRA-LAB-0114 | 1,500 tubes/day |

---

## 4. Patient Directory (15 Pre-Seeded Patients)

| Medical Record # (MRN) | Full Name | Gender | Age / DOB | CNIC Number | Phone Number | Email Address | Residential Address |
|---|---|---|---|---|---|---|---|
| `MR-004521` | Muhammad Ali | Male | 38 (1988-04-12) | `35201-1234567-1` | `0300-1234567` | `m.ali@gmail.com` | House 12-B, Sector C, DHA Phase 5, Lahore |
| `MR-004522` | Fatima Nawaz | Female | 28 (1998-09-21) | `35202-9876543-2` | `0321-9988112` | `fatima.n@gmail.com` | Flat 4, Eden Heights, Jail Road, Lahore |
| `MR-004523` | Zahid Mahmood | Male | 62 (1964-02-10) | `35201-5544332-9` | `0333-4455667` | `zahid.m@gmail.com` | House 88, Shadman 1, Lahore |
| `MR-004524` | Sanaullah Sheikh | Male | 45 (1979-07-15) | `35202-3322114-5` | `0301-8877665` | `sana.sheikh@gmail.com` | House 204, Model Town Block C, Lahore |
| `MR-004525` | Farooq Azam | Male | 54 (1972-11-30) | `35201-7788990-3` | `0322-1122334` | `farooq.azam@gmail.com` | House 15, Sector J, DHA Phase 6, Lahore |
| `MR-004526` | Bushra Bibi | Female | 31 (1995-03-18) | `35201-4455667-8` | `0302-3344556` | `bushra.b@yahoo.com` | Street 9, Cavalry Ground, Lahore |
| `MR-004527` | Tariq Jameel | Male | 49 (1977-08-25) | `35202-1144778-9` | `0312-5566778` | `tjameel@hotmail.com` | House 45, Gulberg III, Lahore |
| `MR-004528` | Zainab Akhtar | Female | 24 (2002-01-14) | `35201-6699881-2` | `0345-6677889` | `zainab.a@gmail.com` | Plot 12, Johar Town Block G, Lahore |
| `MR-004529` | Khurram Shahzad | Male | 41 (1985-06-09) | `35202-8822334-1` | `0306-7788990` | `kshahzad@gmail.com` | House 91, Faisal Town Block B, Lahore |
| `MR-004530` | Amina Begum | Female | 68 (1958-12-04) | `35201-9911223-4` | `0323-8899001` | `amina.begum@gmail.com` | House 7, Allama Iqbal Town, Lahore |
| `MR-004531` | Hamza Rasheed | Male | 19 (2007-05-29) | `35202-2255883-7` | `0304-9900112` | `hamza.r@gmail.com` | Street 3, Garhi Shahu, Lahore |
| `MR-004532` | Nida Yasir | Female | 35 (1991-10-11) | `35201-3377119-6` | `0334-1122445` | `nida.y@gmail.com` | House 33, Garden Town, Lahore |
| `MR-004533` | Usman Ghani | Male | 58 (1968-04-03) | `35202-5588220-3` | `0315-2233556` | `usman.ghani@gmail.com` | House 102, WAPDA Town, Lahore |
| `MR-004534` | Salma Parveen | Female | 50 (1976-09-17) | `35201-7711445-0` | `0346-3344667` | `salma.p@gmail.com` | House 28, Canal View Society, Lahore |
| `MR-004535` | Bilal Tanveer | Male | 29 (1997-02-22) | `35202-9933668-2` | `0307-4455778` | `bilal.t@gmail.com` | House 61, Askari 10, Lahore |

---

## 5. Master Test Catalog & Reference Intervals

### 5.1 Test Profiles
| Profile Code | Profile Name | Department | LOINC | Standard Price (PKR) | Specimen Tube Type | TAT | Auto Verify |
|---|---|---|---|---|---|---|---|
| `P-CBC` | Complete Blood Count (CBC with ESR) | Hematology (`HEM`) | `58410-2` | PKR 1,200.00 | EDTA Whole Blood (Lavender Top) | 120 min | Yes |
| `P-LFT` | Liver Function Tests Complete (LFT) | Biochemistry (`BIO`) | `24325-3` | PKR 2,200.00 | Serum (Gold Top / SST) | 180 min | Yes |
| `P-RFT` | Renal Function Profile (RFT) | Biochemistry (`BIO`) | `24362-6` | PKR 2,100.00 | Serum (Gold Top / SST) | 120 min | Yes |
| `P-LIP` | Lipid Profile Complete (Fasting) | Biochemistry (`BIO`) | `57362-6` | PKR 1,800.00 | Fasting Serum (Gold Top) | 120 min | Yes |
| `P-GLU` | Fasting Blood Glucose (FBG) | Biochemistry (`BIO`) | `1558-6` | PKR 450.00 | Fluoride Plasma (Grey Top) | 60 min | Yes |
| `P-HBA1C` | HbA1c Glycated Hemoglobin | Biochemistry (`BIO`) | `4548-4` | PKR 1,700.00 | EDTA Whole Blood (Lavender Top) | 90 min | Yes |
| `P-TROP-I` | Cardiac Troponin-I (High-Sensitivity STAT) | Immunology (`IMM`) | `49563-0` | PKR 3,500.00 | Serum / Heparin Plasma | 45 min | No (Mandatory Pathologist Hold) |
| `P-TSH` | Thyroid Stimulating Hormone (TSH) | Immunology (`IMM`) | `3016-3` | PKR 1,500.00 | Serum (Gold Top / SST) | 90 min | Yes |
| `P-URINE` | Urine Complete Routine Examination | Pathology (`CPATH`) | `24356-8` | PKR 600.00 | Midstream Clean Catch Urine | 60 min | Yes |

### 5.2 Key Analytes & Biological Reference Ranges
| Analyte Code | Analyte Name | Associated Profile | Units | Normal Range (M) | Normal Range (F) | Critical Panic Threshold |
|---|---|---|---|---|---|---|
| `A-HGB` | Hemoglobin (Hb) | `P-CBC` | g/dL | 13.5 – 17.5 | 12.0 – 15.5 | $< 7.0$ or $> 20.0$ |
| `A-WBC` | Total Leukocytes (WBC) | `P-CBC` | $10^3/\mu\text{L}$ | 4.0 – 11.0 | 4.0 – 11.0 | $< 2.0$ or $> 30.0$ |
| `A-PLT` | Platelet Count | `P-CBC` | $10^3/\mu\text{L}$ | 150 – 450 | 150 – 450 | $< 50$ or $> 1000$ |
| `A-ESR` | Erythrocyte Sedimentation Rate | `P-CBC` | mm/1st hr | 0 – 15 | 0 – 20 | — |
| `A-ALT` | Alanine Aminotransferase (ALT) | `P-LFT` | U/L | 0 – 41 | 0 – 41 | $> 500$ |
| `A-TBIL` | Total Bilirubin | `P-LFT` | mg/dL | 0.2 – 1.2 | 0.2 – 1.2 | $> 15.0$ |
| `A-CREAT` | Serum Creatinine | `P-RFT` | mg/dL | 0.7 – 1.3 | 0.5 – 1.1 | $> 4.0$ |
| `A-UREA` | Blood Urea | `P-RFT` | mg/dL | 15 – 45 | 15 – 45 | $> 100.0$ |
| `A-CHOL` | Total Cholesterol | `P-LIP` | mg/dL | 125 – 200 | 125 – 200 | $> 400.0$ |
| `A-TRIG` | Triglycerides | `P-LIP` | mg/dL | 50 – 150 | 50 – 150 | $> 500.0$ |
| `A-GLU-F` | Fasting Glucose | `P-GLU` | mg/dL | 70 – 99 | 70 – 99 | $< 45$ or $> 200$ |
| `A-HBA1C` | HbA1c | `P-HBA1C` | % | 4.0 – 5.6 | 4.0 – 5.6 | $> 10.0$ |
| `A-TROP-I` | Troponin-I | `P-TROP-I` | ng/mL | 0.000 – 0.040 | 0.000 – 0.040 | $> 0.040$ (STAT Alert) |
| `A-TSH` | Thyroid Stimulating Hormone | `P-TSH` | $\mu\text{IU/mL}$ | 0.40 – 4.20 | 0.40 – 4.20 | — |

---

## 6. Pre-Seeded Diagnostic Orders, Specimens & Financial Billing

| Order Number | Patient Name (MRN) | Referring Doctor | Profiles Ordered | Order Status | Priority | Specimen Barcodes | Net Billed (PKR) | Payment Split Tender | Commission Earned (PKR) |
|---|---|---|---|---|---|---|---|---|---|
| `ORD-2026-99214` | Muhammad Ali (`MR-004521`) | Dr. Asif Khan | CBC, Glucose, RFT | `VERIFIED` | Routine | `BC-99214-01`, `BC-99214-02` | PKR 4,905.00 | Cash (PKR 2,000) + JazzCash (PKR 2,905) | PKR 735.75 (Unsettled) |
| `ORD-2026-99218` | Farooq Azam (`MR-004525`) | Dr. Farhan Riaz | Troponin-I STAT | `IN_PROCESS` | **STAT** | `BC-99218-01` | PKR 3,500.00 | POS Card (PKR 3,500) | PKR 630.00 (Unsettled) |
| `ORD-2026-99215` | Fatima Nawaz (`MR-004522`) | Dr. Sara Malik | Lipids, HbA1c | `VERIFIED` | Routine | `BC-99215-01` | PKR 3,500.00 | EasyPaisa (PKR 3,500) | PKR 500.00 (**Settled via IBFT**) |
| `ORD-2026-99216` | Zahid Mahmood (`MR-004523`) | Dr. Tariq Aziz | RFT, Urine R/E | `VERIFIED` | Routine | `BC-99216-01` | PKR 2,700.00 | Cash (PKR 2,700) | PKR 405.00 (Unsettled) |
| `ORD-2026-99217` | Sanaullah Sheikh (`MR-004524`) | Dr. Ayesha Siddiqua | LFT Complete | `COLLECTED` | Routine | `BC-99217-01` | PKR 2,200.00 | Cash (PKR 2,200) | PKR 264.00 (Unsettled) |
| `ORD-2026-99219` | Bushra Bibi (`MR-004526`) | Dr. Bilquis Bano | TSH | `ORDERED` | Routine | `BC-99219-01` | PKR 1,500.00 | Cash (PKR 1,500) | PKR 150.00 (Unsettled) |

---

## 7. Quality Control & Adverse Incident CAPA Logs

### 7.1 Quality Control (Levey-Jennings Runs)
- **Analyte:** Hemoglobin (`A-HGB`)
  - **Lot Number:** `QC-2026-H2` (Level 2 Normal Target)
  - **Target Mean:** $14.0\text{ g/dL}$ | **Standard Deviation:** $0.32$
  - **Measured Value:** $14.15\text{ g/dL}$ | **Z-Score:** $+0.47\text{ SD}$
  - **Westgard Rule:** $1_{2s}$ warning accepted (In Control).

- **Analyte:** ALT/SGPT (`A-ALT`)
  - **Lot Number:** `QC-2026-B1` (Level 1 Normal Target)
  - **Target Mean:** $35.0\text{ U/L}$ | **Standard Deviation:** $1.8$
  - **Measured Value:** $35.4\text{ U/L}$ | **Z-Score:** $+0.22\text{ SD}$
  - **Westgard Rule:** All rules in control.

### 7.2 Incident & CAPA Log
- **Incident #:** `INC-2026-08`
- **Severity:** Minor
- **Title:** Mislabeled EDTA Tube on Inbound Courier
- **Immediate Action:** Tube rejected immediately; redraw request dispatched to phlebotomist.
- **Root Cause Analysis:** Phlebotomist drew 2 patients sequentially without scanning barcode at bedside.
- **CAPA Corrective Action:** Enforced bedside barcode scanner validation protocol before venipuncture.

---

## 8. Command Reference to Re-Seed or Reset
To re-seed or refresh the database at any time, execute inside the container:
```powershell
docker compose exec web python manage.py seed_data
```



## Step 10 (Phase 20): Lab Admin sample data
`python manage.py seed_data` (core command) also creates, idempotently via `get_or_create`:
- 5 inventory lots at `LHR-HUB-01`: two below reorder level (Sysmex Lyse Reagent, Troponin I Reagent Pack), one expiring in 25 days, two cold-chain.
- Order `ORD-SEED-DUES` with invoice `INV-SEED-DUES`: net PKR 2,500, paid 1,000, dues 1,500, so the dues ledger (page 12) has a row.
Note: `apps/accounts/management/commands/seed_data.py` is an older duplicate command. `core` is listed first in `INSTALLED_APPS`, so `core`'s command is the one that runs. Only `core`'s file gets new steps.

## Step 11 (Phase 24): patient portal login
`patient` / `MedLab2026!` (role PATIENT), linked to MR-004525 Farooq Azam, who has one released troponin report. Idempotent: created only while that patient has no portal account. Booking a home visit as this user needs a phlebotomist assigned at the branch (`phlebotomist` seed user).

## Step 12 (Phase 25)
Client `Packages Limited` (15 percent contract discount, PKR 2,000,000 credit limit). Every released (DELIVERED) order without a code gets a verification code and result hash (idempotent). Look the codes up in the Django shell or the audit trail, then open `http://localhost:3000/v/<code>`.
Sign-in demo helpers: set `VITE_DEMO_LOGIN=false` when building the frontend to hide prefilled credentials and quick role buttons.
All earlier tokens stop working after this phase (login now rotates tokens). Sign in again.

## Step 13 (Phase 29)

Adds derived analytes A-LDL, A-EGFR and A-ANC with reference intervals. Safe to run repeatedly.

## Step 14 (Phase 31)

Creates all-day (CUSTOM) rosters for today for the phlebotomist, technician and pathologist demo users so a new order always has people on shift. Rosters are dated today, so rerun seed_data on a new day. Step 8 now looks up the technician roster by shift type so both rosters can exist.

## Step 15 (Phase 36)

Sets demo cost prices to 60 percent of the fee, only for tests whose cost is still 0. Replace with real costs in Tests and Prices.
