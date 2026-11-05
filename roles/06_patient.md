# Patient / Consumer — Complete System Flow

## Who Is This Role?
The Patient is the end consumer of laboratory services. Their portal is designed for maximum accessibility, minimal friction, and empowering self-service. It covers registration, appointment booking, payment, result access, and longitudinal health tracking.

---

## Registration & Onboarding Flow

### Option A: Walk-In (Registered by Receptionist)
1. Receptionist creates patient record at front desk
2. System sends SMS/WhatsApp to patient: "Your account has been created at [Lab Name]. Access your results at [portal link]. Your login: [phone number]. Set your password: [link]"
3. Patient sets password via link → account activated

### Option B: Self-Registration (Online)
1. Patient visits patient portal (`/patient`) or mobile app
2. Enters: full name, date of birth, sex, phone number, email (optional)
3. Phone number verified via OTP
4. Uploads CNIC/ID (optional, for identity verification)
5. Account created → patient can book appointments or check if existing records are linked

---

## Login Flow
1. Enter phone number or email + password
2. OTP verification (optional, configurable)
3. Land on Patient Home Dashboard
4. Biometric login supported on mobile app (fingerprint/Face ID)

---

## What They CAN Do

### 1. Patient Home Dashboard
- Summary: upcoming appointments, reports ready, pending payments
- Quick links: Book Appointment, View Reports, Pay Online, Track Phlebotomist
- Health alerts: any critical values from recent reports (displayed prominently)
- Notification center: all SMS/WhatsApp/email notifications in one place

### 2. Self-Registration & Appointment Booking
- Book appointment for lab visit:
  - Select branch (with address and map)
  - Select date and time slot
  - Receive confirmation SMS/WhatsApp with appointment details
  - Add to calendar (Google/Apple calendar integration)
- Book home sample collection:
  - Enter collection address
  - Select date and time window
  - System assigns available phlebotomist
  - Receive confirmation with phlebotomist name and contact
- Reschedule or cancel appointment (up to configurable hours before appointment)

### 3. Home Sampling GPS Tracker
- On day of home collection: real-time map showing phlebotomist's location
- Estimated arrival time
- Phlebotomist contact number (click to call)
- Status updates: Assigned → En Route → Arrived → Sample Collected
- Post-collection: confirmation notification with expected report time

### 4. Online Payment
- Pay for tests online before visiting (pre-payment)
- Pay outstanding dues online
- Payment methods: credit/debit card, JazzCash, EasyPaisa, bank transfer
- View payment history: all past transactions with receipts
- Download receipts as PDF
- Insurance: upload insurance card, system checks coverage and shows co-pay amount

### 5. Diagnostic Report Vault
- List of all test reports: date, tests, status (Pending / Ready)
- View report online (web viewer with clean formatting)
- Download PDF report (QR-coded, digitally signed)
- Share report: generate a secure time-limited share link (for sending to another doctor)
- Print report from browser
- Reports stored permanently — accessible anytime

### 6. Longitudinal Health Profile
- Visual graphs of key health markers over time:
  - Blood glucose / HbA1c trends
  - Lipid profile trends (LDL, HDL, Total Cholesterol)
  - Hemoglobin trends
  - Kidney function (creatinine, eGFR)
  - Thyroid function (TSH)
  - Any analyte with multiple historical results
- Date range selector: view last 3 months, 6 months, 1 year, all time
- Reference range overlay on graphs: see when values were in/out of normal range
- Export health summary as PDF (useful for doctor consultations)

### 7. Notifications & Communication
- SMS: report ready, appointment reminder, payment receipt
- WhatsApp: report PDF delivery, appointment confirmation
- Email: detailed report, invoice
- In-app push notifications (mobile app)
- Manage notification preferences: choose which channels to receive which notifications

### 8. Profile Management
- Update contact information
- Change password
- Add/update insurance information
- Manage linked family members (if family account feature enabled):
  - Add spouse, children under 18
  - View their reports from same account
  - Book appointments for them

---

## What They CANNOT Do
- View other patients' records
- Modify their own test results or clinical data
- Access lab operational data (staff, inventory, finances)
- View referring doctor information beyond the doctor's name on their report
- Cancel a test after sample has been collected (must contact lab)
- Access reports of other patients even if they paid for them

---

## Privacy & Security
- All PHI encrypted in transit (TLS 1.3) and at rest (AES-256)
- Patient can request data export (GDPR/PDPA compliance)
- Patient can request account deletion (subject to legal data retention requirements)
- Report share links expire after 48 hours and can be revoked
- Login activity log: patient can see all recent logins to their account

---

## Scalability Considerations
- Patient portal is a Progressive Web App (PWA) — works on any device without app install
- Native mobile apps (iOS/Android) for enhanced features (biometric login, push notifications, GPS tracking)
- Report PDF generation is async — patient notified when ready rather than waiting
- Longitudinal graphs use client-side charting (Chart.js/D3) with paginated data loading for performance
- GPS tracking uses WebSocket for real-time updates without polling
