# Referring Doctor / Physician — Complete System Flow

## Who Is This Role?
The Referring Doctor is an external clinical partner who sends patients to the laboratory. They access a dedicated web portal to place orders, track their patients' results, and monitor their commission earnings. This role is critical for business development and must offer a seamless, trust-building experience.

---

## Onboarding Flow
1. Lab admin creates doctor profile in the system:
   - Full name, specialty, clinic/hospital affiliation
   - Contact: phone, email, WhatsApp
   - License number (PMDC registration)
   - Commission structure assigned (percentage or flat-fee per configured rules)
   - Login credentials generated and sent via email/SMS
2. Doctor receives welcome email with portal link and temporary password
3. First login: forced password change + profile completion
4. Optional: set up 2FA for enhanced security

---

## Login Flow
1. Navigate to Doctor Portal (`/doctor`)
2. Email + password
3. Optional MFA (SMS OTP)
4. Land on Doctor Overview Dashboard
5. Session timeout: 2 hours inactivity

---

## What They CAN Do

### 1. Doctor Overview Dashboard
- Summary cards:
  - Total patients referred this month
  - Reports ready for download (pending pickup)
  - Commission earned this month
  - Outstanding commission balance
- Recent activity feed: last 10 patient referrals with status
- Quick action buttons: New Order, View Reports, Commission Statement

### 2. Electronic Order Entry (CPOE — Computerized Physician Order Entry)
- Search patient: by name, phone, CNIC, or MR number
- New patient: fill basic demographics (lab will complete full registration on arrival)
- Select tests: searchable catalog with descriptions and turnaround times
- Add clinical notes / diagnosis code (ICD-10) for context
- Set priority: Routine / STAT
- Submit order → system generates:
  - Order reference number
  - Prepopulated intake alert at lab front desk
  - Patient notification (if phone number provided): "Your doctor has ordered tests at [Lab Name]. Please visit at your convenience."
- Doctor can track order status in real time after submission

### 3. Patient Result Roster
- List of all patients referred by this doctor
- Columns: patient name, MR number, tests ordered, order date, status, report availability
- Status indicators:
  - Sample Pending (patient hasn't visited yet)
  - Sample Collected
  - In Process
  - Verified — Ready
  - Delivered
- Filter by: date range, status, test type
- Click any patient → view their result summary
- Download finalized PDF report (QR-coded, digitally signed)
- Bulk download: select multiple patients → download all reports as ZIP

### 4. Real-Time Report Notifications
- Push notification / SMS / WhatsApp / email when a patient's report is verified and ready
- Critical value alerts: immediate notification if any of their referred patients has a critical result
- Doctor can acknowledge critical value receipt (logged for compliance)

### 5. Commission Ledger & Payouts
- Detailed commission statement:
  - Date | Patient Name | Tests | Total Bill | Commission Rate | Commission Earned
- Monthly summary: total referrals, total billed, total commission earned
- Payment history: dates and amounts of past payouts
- Outstanding balance: amount owed but not yet paid
- Download commission statement as PDF (for their own accounting)
- Dispute a commission entry: flag with note → lab admin notified to review

### 6. Performance Analytics (Self-View)
- My referral trends: month-over-month referral volume chart
- Most ordered tests by my patients
- Average TAT for my patients' reports
- Patient demographics summary (age/sex distribution of referred patients)

### 7. Profile Management
- Update contact information (phone, email, clinic address)
- Change password
- Manage notification preferences (SMS, email, WhatsApp, push)
- View their assigned commission structure (read-only — cannot modify)

---

## What They CANNOT Do
- Access other doctors' patients or commission data
- Modify test results or patient clinical data
- Access lab financial data beyond their own commission ledger
- Change their own commission structure
- Access technician or staff information
- View branch operational data
- Cancel or modify orders once sample has been collected (must contact lab directly)

---

## Scalability Considerations
- Doctor portal is a separate frontend application with its own authentication domain
- Commission calculations run asynchronously — ledger updates within seconds of payment confirmation
- Report download links are time-limited signed URLs (expire after 48 hours for security)
- WhatsApp notifications via WhatsApp Business API with message templates pre-approved
- CPOE orders sync to lab worklist in real time via WebSocket or server-sent events
