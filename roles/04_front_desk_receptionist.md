# Front Desk Receptionist — Complete System Flow

## Who Is This Role?
The Receptionist is the first point of contact for patients. They handle patient registration, test ordering, payment collection, sample dispatch, and report delivery. Their interface is optimized for speed at the counter with minimal clinical complexity.

---

## Login Flow
1. Login with Employee ID + Password
2. System auto-assigns to their branch
3. Land on Front Desk Dashboard
4. Session tied to their POS terminal/cash drawer
5. All transactions linked to their user ID for end-of-day reconciliation

---

## What They CAN Do

### 1. Patient Registration

#### New Patient
- Search first: system enforces duplicate check before creating new record
  - Search by: name + DOB, phone number, national ID (CNIC), MR number
- If no match found: create new patient record
  - Full name, DOB, sex, contact number, address
  - National ID / passport number
  - Emergency contact
  - Insurance details (if applicable)
  - Referring doctor (mandatory field — select from doctor database)
- AI-OCR option: scan CNIC/passport → auto-populate fields → receptionist verifies
- System assigns Unique Patient Identifier (UPI) / MR number automatically
- Duplicate prevention: if similar record found, system shows match and asks to confirm before creating new

#### Returning Patient
- Scan MR number barcode or search by name/phone/CNIC
- Review and update demographics if changed (address, phone, insurance)
- All updates logged in audit trail

### 2. Test Ordering (Order Entry)
- Select test profiles from catalog (searchable by name, code, category)
- System shows price for each selected test
- Apply discounts:
  - Percentage discount (requires admin approval above threshold)
  - Fixed amount discount
  - Doctor-specific discount (pre-configured by admin)
  - Corporate/insurance package pricing (auto-applied if patient linked to corporate account)
- Order summary: itemized list of tests, individual prices, discounts, total
- Confirm referring doctor linked to this order
- Mark order priority: Routine / STAT / Urgent
- Add clinical notes from doctor's referral slip (free text)
- Confirm and generate accession number + barcode labels for sample tubes

### 3. Payment Collection (POS)

#### Payment Methods Supported
- Cash
- Credit/Debit card (POS terminal integration)
- Mobile wallet (JazzCash, EasyPaisa, SadaPay)
- Bank transfer (reference number recorded)
- Insurance (direct billing to insurer)
- Corporate account (bill to company — no immediate payment)
- Partial payment (record amount paid, remaining as patient due)

#### Payment Flow
1. System displays total amount due
2. Receptionist selects payment method(s) — split payment supported
3. For cash: enter amount received → system calculates change
4. For card: terminal processes payment → confirmation code recorded
5. For insurance: verify coverage, apply co-pay, submit claim electronically
6. Receipt generated: printed and/or sent via SMS/WhatsApp/email
7. Transaction linked to: patient record, order, referring doctor, receptionist ID, timestamp

#### Receipts & Invoices
- Print receipt at counter
- Send digital receipt via SMS/WhatsApp
- Generate formal invoice (for insurance or corporate clients)
- Duplicate receipt reprint: available for same-day transactions

#### Refunds
- Receptionist can initiate refund request
- Refund requires admin approval above a configurable threshold
- Approved refunds processed back to original payment method
- Full audit trail: who requested, who approved, amount, reason

### 4. Sample Collection Coordination
- After payment: system prints barcode labels for required sample tubes
- Receptionist hands labels to phlebotomist or patient (for self-collection)
- Track sample collection status: Pending → Collected → Dispatched to Lab
- For home collection: schedule appointment, assign phlebotomist, generate GPS tracking link for patient

### 5. Report Delivery
- Check report status: Pending / In-Process / Verified / Ready for Delivery
- Deliver report to patient:
  - Print physical report
  - Send via SMS/WhatsApp (automated on verification, or manual trigger)
  - Email PDF report
  - Patient portal (patient accesses themselves)
- Confirm delivery: log delivery method and timestamp
- For urgent/critical reports: system flags and requires immediate notification

### 6. Patient Dues Management
- View outstanding balance for any patient
- Accept partial or full payment for outstanding dues
- Generate updated receipt after payment
- Cannot write off dues (admin only)

### 7. Daily Cash Summary (End of Shift)
- View their own transactions for the day: total cash, card, digital wallet collected
- Print cash summary report for handover to admin
- Cannot modify or delete transactions

---

## What They CANNOT Do
- Access clinical results or modify test data
- View or modify commission structures
- Access financial analytics or branch-level reports
- Approve discounts above their configured threshold
- Process refunds above their configured threshold without admin approval
- Access other branches' patient records (unless multi-branch access granted)
- Modify test catalog or pricing
- View technician shift details or performance data
- Delete patient records

---

## Scalability Considerations
- POS module supports offline mode: transactions queued locally and synced when connectivity restored
- Barcode label printing supports thermal printers via direct USB or network print server
- Insurance claim submission via HL7 or direct payer API integration
- Receipt delivery via SMS gateway (Twilio, local Pakistani SMS providers) and WhatsApp Business API
