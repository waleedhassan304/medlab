# Shift Management System — Complete Architecture

## Overview
The Shift Management System governs how laboratory staff are scheduled, tracked, and evaluated. It is tightly integrated with the clinical workflow — a technician's shift context determines which samples appear in their worklist, which results are attributed to them, and how their performance is measured.

---

## 1. Shift Configuration

### Shift Templates
Admins define reusable shift templates:

| Template Name | Start Time | End Time | Duration | Applicable Roles |
|---------------|------------|----------|----------|-----------------|
| Morning | 07:00 | 15:00 | 8 hours | Technician, Phlebotomist, Receptionist |
| Evening | 15:00 | 23:00 | 8 hours | Technician, Phlebotomist, Receptionist |
| Night | 23:00 | 07:00 | 8 hours | Technician (skeleton crew) |
| Half Day AM | 07:00 | 13:00 | 6 hours | Any |
| Half Day PM | 13:00 | 19:00 | 6 hours | Any |
| Extended | 07:00 | 19:00 | 12 hours | Senior Technician, Pathologist |
| On-Call | Variable | Variable | Variable | Pathologist |

Custom templates can be created with any start/end time.

### Department Assignment
Each shift assignment specifies:
- Employee
- Shift template
- Date (or recurring pattern)
- Department/bench: Hematology / Biochemistry / Microbiology / Histopathology / Immunology / Front Desk / Phlebotomy
- Role for this shift (a senior tech may cover as supervisor on some shifts)

---

## 2. Schedule Management

### Weekly Schedule Builder
- Calendar view: week grid with employees as rows, days as columns
- Drag-and-drop shift assignment
- Copy previous week's schedule as starting template
- Conflict detection:
  - Double-booking: same employee assigned to two overlapping shifts
  - Minimum rest period violation: less than 8 hours between shifts
  - Overtime threshold: more than 48 hours in a week
- Minimum staffing enforcement: alert if a shift has fewer than required staff per department
- Publish schedule: once published, employees receive notification with their schedule

### Recurring Schedules
- Set rotating patterns: e.g., 2 days morning → 2 days evening → 2 days off
- Auto-generate schedule for next 4 weeks based on rotation pattern
- Override individual days within a recurring pattern

### Shift Swap & Leave Management
- Employee submits swap request: "I want to swap my Monday morning shift with [colleague]"
- Colleague receives notification and accepts/declines
- Admin reviews and approves/rejects
- Leave requests: employee submits → admin approves → shift marked as absent/leave
- Leave types: Annual Leave, Sick Leave, Emergency Leave, Training Day
- Leave balance tracking per employee

---

## 3. Clock-In / Clock-Out System

### Automated Clock-In
- When technician logs into the LIMS during their scheduled shift window: auto clock-in recorded
- Clock-in window: configurable (e.g., up to 30 minutes before shift start)
- Late clock-in: flagged if login occurs after shift start time + grace period (e.g., 10 minutes)

### Manual Clock-In Override
- Admin can manually record clock-in/out for an employee
- Mandatory reason required (e.g., "System was down", "Employee forgot to log in")
- Override logged in audit trail

### Clock-Out
- Technician completes shift handover checklist → system records clock-out
- Forced clock-out: if technician forgets, admin can clock them out with note
- Overtime: if clock-out is after scheduled end time, overtime hours calculated

### Attendance Record
Per employee, per day:
- Scheduled shift
- Actual clock-in time
- Actual clock-out time
- Total hours worked
- Overtime hours
- Status: Present / Late / Absent / On Leave / Half Day

---

## 4. Shift Activity Records — Technician Performance

### What Is Tracked Per Shift
Every action a technician performs during their shift is attributed to that shift:

#### Patient & Sample Metrics
- Total patients attended (samples received and processed)
- Samples accessioned (scanned and accepted)
- Samples rejected (with rejection reasons breakdown)
- STAT samples processed
- Routine samples processed

#### Test Processing Metrics
- Total tests resulted (manual entry)
- Total tests resulted (machine-interfaced — auto-populated)
- Tests verified (for senior techs/pathologists)
- Tests sent for repeat
- Tests overridden (with reasons)

#### Quality Metrics
- QC runs performed
- QC passes / failures
- Delta check flags triggered
- Delta check flags confirmed as correct vs. sent for repeat
- Critical values generated and communicated

#### Financial Metrics (Admin View Only — Not Visible to Technician)
- Total revenue value of tests processed during their shift
- Average revenue per patient for their shift

#### Time Metrics
- Average result entry time per test
- Average TAT contribution (time from sample receipt to result entry)
- Time spent on QC

### Shift Summary Report (Auto-Generated at Clock-Out)
```
Shift Summary — [Technician Name]
Date: [Date]
Shift: [Morning/Evening/Night]
Department: [Hematology/Biochemistry/etc.]
Clock-In: [Time] | Clock-Out: [Time] | Total Hours: [X]

Patients Attended: [N]
Samples Accessioned: [N]
Samples Rejected: [N] ([rejection reasons])
Tests Resulted: [N] (Manual: [N] | Machine: [N])
Tests Verified: [N]
QC Runs: [N] (Pass: [N] | Fail: [N])
Critical Values: [N]
Overrides: [N]

Pending at Handover: [N samples/tests still in progress]
Handover Notes: [text entered by technician]
```

---

## 5. Patient List Linked to Shift

### Technician's Patient List (During Shift)
- Every patient whose sample was processed by this technician during this shift is linked
- Accessible from: Shift Dashboard → "My Patients Today"
- Columns: Patient Name | MR Number | Tests | Status | Result Entry Time | Verified By
- Click any patient → view their full test order and results
- Filter by: status (pending/resulted/verified), test type, priority

### Historical Shift Patient Lists
- Technician can view their patient lists from past shifts
- Admin can view any technician's patient list for any shift
- Useful for: tracing errors, performance review, medicolegal queries

---

## 6. Performance Analytics

### Individual Technician Dashboard (Admin View)
- Monthly performance summary:
  - Total shifts worked
  - Total patients attended
  - Total tests processed
  - Average tests per shift
  - Rejection rate (their rejections / their total samples)
  - QC failure rate
  - Override rate
  - Average TAT contribution
- Trend charts: month-over-month performance
- Comparison to department benchmark

### Department Performance Dashboard
- Compare all technicians in a department side by side
- Identify top performers and those needing support
- Shift-level comparison: which shift (morning/evening/night) has best throughput

### Monthly Productivity Report (Exportable)
- Per technician: all shifts, all metrics
- Suitable for HR review, performance appraisals, payroll calculations
- Export as PDF or Excel

---

## 7. Compliance & Regulatory Integration

### PHC Duty Roster
- Auto-generate PHC-compliant duty roster from shift schedule
- Includes: employee name, qualification, department, shift times
- Exportable as PDF for PHC inspection
- Historical rosters archived for 5 years

### Minimum Staffing Compliance
- System enforces minimum qualified staff per department per shift
- Alert if a shift is published with insufficient qualified staff
- Qualification check: only staff with relevant credentials can be assigned to specific departments (e.g., only PMDC-registered staff for certain roles)

---

## 8. Notifications & Alerts

### To Technician
- Shift reminder: 1 hour before shift start (SMS/push notification)
- Shift swap request received
- Schedule published for next week
- Overtime alert: approaching maximum hours

### To Admin
- Late clock-in: technician hasn't logged in 15 minutes after shift start
- Absent: technician hasn't logged in 30 minutes after shift start → immediate alert
- Understaffed shift: a shift is starting with fewer than minimum required staff
- Overtime threshold reached for an employee

---

## 9. Integration with Clinical Workflow

### Worklist Routing
- When a sample is accessioned, it is routed to the worklist of the department currently on shift
- If a technician is assigned to Hematology for this shift, only Hematology samples appear in their worklist
- STAT samples appear in ALL relevant technicians' worklists simultaneously

### Result Attribution
- Every result entered is permanently attributed to:
  - The technician who entered it
  - The shift during which it was entered
  - The department/bench
- This attribution is immutable — cannot be changed after verification

### Handover Continuity
- Samples not completed by end of shift automatically appear in incoming shift's worklist
- Handover notes from outgoing technician visible to incoming technician
- No sample falls through the cracks between shifts
