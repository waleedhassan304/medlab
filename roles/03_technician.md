# Laboratory Technician — Complete System Flow

## Who Is This Role?
The Lab Technician is the primary clinical operator. They perform sample accessioning, result entry, quality control, and report verification. Their interface is optimized for speed, accuracy, and minimal cognitive load in a high-throughput environment. This role also covers Senior Technicians and Pathologists (with elevated verification permissions).

---

## Login & Shift Start Flow

### Step 1: Login
1. Navigate to technician portal (`/lab` or dedicated kiosk terminal)
2. Enter Employee ID + Password (or scan employee badge/biometric)
3. MFA if configured (SMS OTP or TOTP)
4. System checks: is this user scheduled for a shift right now?
   - If YES → proceed to shift dashboard
   - If NO → display warning "You are not scheduled for this shift. Proceed anyway?" (requires supervisor override code)
5. Login event logged: timestamp, IP, device, branch

### Step 2: Shift Clock-In
- System auto-records clock-in time
- Technician selects their assigned bench/department for this shift (e.g., Hematology, Biochemistry)
- If multiple departments assigned: can switch active department during shift
- Shift handover review: read any notes left by previous shift technician
- Acknowledge pending critical samples flagged from previous shift

### Step 3: Active Shift Dashboard
Displays:
- Current shift: start time, assigned department, elapsed time
- Today's stats (live updating):
  - Patients attended so far
  - Tests resulted
  - Tests pending
  - QC status (Pass/Fail/Pending)
- Pending worklist count with urgency indicators (STAT vs. Routine)
- Any critical value alerts requiring immediate action

---

## What They CAN Do

### 1. Sample Accessioning & Barcode Station
- Scan incoming sample tubes via barcode scanner or manual entry of accession number
- System fetches linked patient record and test orders instantly
- Verify sample details: patient name, DOB, test ordered, collection time, tube type
- Print barcode labels for aliquots (split samples for multiple departments)
- Record sample receipt timestamp (chain of custody)
- Log sample condition on receipt:
  - Acceptable
  - Hemolyzed (mild/moderate/severe)
  - Lipemic
  - Clotted
  - Insufficient volume
  - Wrong tube type
  - Unlabeled

#### Sample Rejection Workflow
- Select rejection reason from standardized code list
- System automatically:
  - Notifies front desk to contact patient/referring doctor
  - Sends redraw request notification to referring doctor portal
  - Logs rejection event in QA metrics
  - Updates sample status to "Rejected — Redraw Required"
- Technician cannot proceed with rejected sample unless override approved by admin

### 2. Dynamic Pending Worklist
- Auto-refreshing queue of all samples assigned to this technician's department/bench
- Sorted by: priority (STAT first), collection time, TAT deadline
- Each entry shows:
  - Patient name, age, sex, MR number
  - Test profile ordered
  - Collection time and TAT deadline (color-coded: green = on time, yellow = approaching, red = overdue)
  - Referring doctor name
- Click any entry to open the result entry screen
- Filter by: test category, priority, status
- STAT samples highlighted with distinct visual indicator and audio alert option

### 3. Result Entry & Verification Screen

#### Manual Result Entry
- Patient header: name, age, sex, MR number, referring doctor
- Test profile with individual analyte rows
- For each analyte:
  - Blank input field for result value
  - Unit of measurement (auto-populated)
  - Reference range (demographically adjusted: age/sex/ethnicity)
  - Patient's last result for this analyte (delta check baseline)
  - Color-coded real-time feedback as value is typed:
    - Green: within normal range
    - Yellow: borderline / mildly abnormal
    - Blue: below critical low
    - Red: above critical high
    - Orange: delta check flag (significant change from previous result)
- Tab-key navigation between fields for speed
- Numeric keypad optimized layout for bench terminals

#### Automated Machine-Interfaced Results
- HL7 messages from analyzers auto-populate result fields
- Technician reviews pre-filled values (cannot be skipped — must acknowledge each critical flag)
- Override option: if machine result appears erroneous, technician can manually override with mandatory reason note
- Override logged in audit trail with original machine value preserved

#### Integrated Clinical Calculators
Auto-calculated parameters (triggered when base analytes are entered):
- eGFR (from serum creatinine, age, sex, ethnicity)
- LDL Cholesterol (Friedewald equation from total cholesterol, HDL, triglycerides)
- ASCVD 10-year risk score
- Fatty Liver Index (FLI)
- Anion Gap
- Corrected Calcium
- CURB-65 pneumonia severity score
- BMI (if height/weight available)
- All calculated values displayed with formula reference and input variables used

#### Delta Check System
- Automatic comparison of current result vs. patient's previous result for same analyte
- Configurable delta thresholds per analyte (e.g., Hemoglobin change >3 g/dL flagged)
- Delta flag types:
  - Absolute change (e.g., Na+ changed by >10 mEq/L)
  - Percentage change (e.g., WBC increased by >50%)
  - Direction change (e.g., result was high, now critically low)
- Delta flag requires technician to: confirm result is correct OR repeat the test

#### Result Verification Levels
- Junior Technician: can enter results, submit for verification (cannot self-verify)
- Senior Technician: can verify routine results
- Pathologist: can verify all results including critical values and morphology reports
- Verified results are locked — no further edits without admin-approved unlock + full audit trail

### 4. Quality Control (QC) Monitor
- Daily QC must be run and passed before patient results can be entered (system enforces this)
- Levey-Jennings (LJ) chart per analyte per analyzer: visual plot of QC runs over time
- Westgard rules auto-applied:
  - 1-2s warning rule
  - 1-3s rejection rule
  - 2-2s rejection rule
  - R-4s rejection rule
  - 4-1s rejection rule
  - 10x rejection rule
- QC status per analyzer: Pass / Warning / Fail
- If QC fails: system locks that analyzer for patient result entry until QC is repeated and passes
- QC failure logged with: technician ID, time, rule violated, corrective action taken
- QC summary report: daily pass/fail history per analyzer

### 5. Shift Activity Record (Technician's Own View)
The technician can view their own shift performance in real time:
- Patients attended this shift: count with list (click to open any patient record)
- Tests resulted: breakdown by test category
- Tests pending: what still needs to be done
- Verifications performed
- Rejections logged
- QC runs performed
- Overrides made (with reasons)
- Time per test (average result entry time — for self-monitoring)

### 6. Shift Handover
- Before clocking out, technician must complete handover checklist:
  - Document all pending STAT samples with current status
  - Note any critical values communicated to doctors
  - Flag any equipment issues encountered
  - Record any pending QC failures and actions taken
- Handover notes visible to incoming shift technician immediately on their login
- System prevents clock-out if there are unacknowledged critical value alerts

### 7. Report Preview
- Technician can preview the formatted PDF report before it is released
- Cannot release report to patient/doctor — that requires verification by authorized role
- Can flag a report for pathologist review with a note

### 8. Communication
- Internal messaging to admin/pathologist for clinical queries
- Critical value notification log: record of which doctor was called, time, person spoken to
- Critical value communication is mandatory and tracked — system prompts technician to log the call

---

## What They CANNOT Do
- Access financial data, billing, or commission information
- View or modify other technicians' results (unless assigned as verifier)
- Release/dispatch reports to patients or doctors
- Modify patient demographic information
- Access inventory management or procurement
- View referring doctor commission structures
- Modify QC rules or reference ranges
- Access other branches' data
- Delete any records (only admins can initiate deletion workflows)
- Clock in outside their scheduled shift without supervisor override

---

## Shift End Flow
1. Complete handover notes
2. Acknowledge all critical value alerts
3. Confirm no pending STAT samples without status update
4. System records clock-out time
5. Shift summary auto-generated:
   - Total time on shift
   - Patients attended
   - Tests resulted
   - QC runs
   - Any incidents logged
6. Summary visible to admin immediately

---

## Scalability Considerations
- Pending worklist uses real-time WebSocket updates — no page refresh needed
- Result entry screen pre-loads patient history asynchronously for zero-wait delta checks
- QC charts rendered client-side from pre-aggregated data for instant load
- Shift activity records written to a separate analytics store to avoid impacting clinical DB performance
- Barcode scanning supports USB HID, Bluetooth, and camera-based scanning for flexible hardware setups
