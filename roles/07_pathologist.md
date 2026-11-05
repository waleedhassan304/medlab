# Pathologist / Senior Verifier — Complete System Flow

## Who Is This Role?
The Pathologist is the clinical authority responsible for final result verification, critical value management, and morphological reporting. They have elevated clinical permissions compared to a standard technician but no access to financial or administrative functions. This role may also cover Lab Director or Chief Medical Officer in smaller facilities.

---

## Login Flow
1. Login with credentials (same portal as technician, different role)
2. MFA enforced (mandatory for this role — clinical accountability)
3. Land on Pathologist Verification Dashboard
4. Digital signature certificate loaded on login (used for report signing)

---

## What They CAN Do

### 1. Verification Dashboard
- Queue of all results pending pathologist verification:
  - Critical values (highest priority — flagged red)
  - Delta check failures
  - QC-flagged results
  - Morphology reports requiring narrative
  - Results held by junior technicians for senior review
- Sort by: priority, TAT deadline, test type, branch
- Filter by: department, technician, date

### 2. Result Review & Final Verification
- Full result view: all analytes with values, reference ranges, delta check flags
- Patient history panel: previous results for same tests (last 5 results)
- Machine raw data view: original HL7 message from analyzer (for audit)
- Technician notes: any comments left during result entry
- Actions available:
  - Verify and Release: digitally sign and release report
  - Hold for Repeat: send sample back for repeat testing with reason
  - Override Value: change a result with mandatory reason (full audit trail)
  - Add Interpretive Comment: append clinical narrative to report
  - Reject Report: reject with reason (e.g., QC failure, sample integrity issue)

### 3. Morphology & Narrative Reporting
- Rich text editor for histopathology, cytology, and microbiology reports
- Template library: pre-built report templates for common findings
- Image attachment: attach microscopy images or digital pathology slides to report
- Diagnosis coding: map findings to ICD-10 codes
- Differential diagnosis suggestions (AI-assisted, optional)

### 4. Critical Value Management
- View all critical values generated today across their assigned departments
- Confirm critical value was communicated to referring doctor (log: doctor name, time, method)
- If not yet communicated: system provides doctor's contact details and logs the call
- Critical value communication is mandatory before report release

### 5. QC Review & Approval
- Review QC failures flagged by technicians
- Approve corrective actions taken
- Authorize instrument re-activation after QC failure resolution
- Review Levey-Jennings charts for systematic trends
- Sign off on daily QC summary

### 6. Report Dispatch Authorization
- Final authority to release reports to patient portal and doctor portal
- Batch release: verify and release multiple routine reports simultaneously
- Individual release: review each result before releasing (for complex cases)
- Digital signature automatically appended to PDF report on release
- QR code embedded in report links to tamper-proof online verification

### 7. Interpretive Comments Library
- Manage personal library of commonly used interpretive comments
- Share comment templates with junior technicians (read-only for them)
- Comments auto-suggest based on result pattern (AI-assisted)

### 8. Consultation & Second Opinion
- Flag a case for second opinion from another pathologist
- Internal messaging for clinical discussion
- Case conference log: document multi-pathologist discussions

---

## What They CANNOT Do
- Access financial data, billing, or commission information
- Modify patient demographic information
- Access inventory or procurement
- Manage staff schedules or shifts
- Access other branches' data unless explicitly granted
- Delete audit log entries
- Modify QC rules or reference ranges (Super Admin only)

---

## Scalability Considerations
- Digital signature uses PKI (Public Key Infrastructure) — each pathologist has a unique certificate
- Batch verification processes results asynchronously to handle high-volume periods
- Interpretive comment AI suggestions run as a separate inference service (no impact on core DB)
- Critical value communication log is a separate high-priority table with real-time alerts
