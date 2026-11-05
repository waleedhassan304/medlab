# Accounts & Payments System — Complete Architecture

## Overview
The financial engine of the LIMS is a fully integrated Revenue Cycle Management (RCM) system. It handles everything from point-of-sale billing to multi-branch consolidation, insurance claims, doctor commission settlements, and real-time financial analytics. Every financial transaction is double-entry, auditable, and linked to the clinical record that generated it.

---

## 1. Point of Sale (POS) — Transaction Flow

### Order-to-Payment Flow
```
Patient Registration
       ↓
Test Selection (from catalog)
       ↓
Pricing Engine applies:
  - Base price from master catalog
  - Doctor-specific discount (if configured)
  - Corporate/insurance package pricing
  - Manual discount (within receptionist's limit)
       ↓
Invoice Generated (itemized)
       ↓
Payment Collected (one or multiple methods)
       ↓
Receipt Issued (print + digital)
       ↓
Transaction Posted to Ledger
       ↓
Commission Calculated & Posted to Doctor Ledger
       ↓
Sample Collection Authorized
```

### Invoice Structure
- Invoice Number: auto-generated, sequential, branch-prefixed (e.g., LHR-2026-00045231)
- Line items: each test with individual price
- Discounts: itemized per test or as overall discount
- Subtotal, tax (if applicable), total
- Payment method(s) used
- Referring doctor name
- Receptionist ID and timestamp
- Branch details

### Payment Methods
| Method | Flow | Notes |
|--------|------|-------|
| Cash | Enter amount → calculate change → confirm | Tied to cash drawer |
| Credit/Debit Card | POS terminal integration → approval code recorded | Supports Visa, Mastercard, UnionPay |
| JazzCash | QR code or phone number → OTP confirmation | Real-time API |
| EasyPaisa | QR code or phone number → OTP confirmation | Real-time API |
| Bank Transfer | Reference number recorded manually | Verified by admin |
| Insurance | Coverage verified → co-pay collected → claim submitted | Async claim processing |
| Corporate Account | Bill to company → no immediate payment | Monthly invoice to company |
| Partial Payment | Record amount paid → remainder as patient due | Balance tracked in dues ledger |

---

## 2. Patient Dues Ledger

### Structure
- Every patient has a running balance account
- Debits: test charges, any additional fees
- Credits: payments received, insurance reimbursements, write-offs
- Balance = Total Charged − Total Paid

### Dues Management
- Receptionist: can view and accept payments
- Admin: can view, accept payments, apply write-offs, send reminders
- Automated reminders: SMS/WhatsApp at configurable intervals (e.g., 7 days, 14 days, 30 days after due date)
- Aging report: categorize dues by age (0–30, 31–60, 61–90, 90+ days)
- Collection workflow: flag overdue accounts → assign to collections staff → track follow-up actions

### Patient Account Statement
- Full transaction history: all charges, payments, adjustments
- Current balance
- Downloadable as PDF
- Shareable with patient via portal

---

## 3. Doctor Commission System

### Commission Calculation Engine

#### Percentage Model
```
Commission = Test Price × Doctor Commission Rate %
Example: PKR 2,000 test × 15% = PKR 300 commission
```

#### Flat Fee Model
```
Commission = Fixed amount per test/profile
Example: CBC ordered → PKR 150 flat fee regardless of test price
```

#### Tiered Model
```
Tier 1: 0–50 referrals/month → 10% commission
Tier 2: 51–100 referrals/month → 12% commission
Tier 3: 100+ referrals/month → 15% commission
System auto-applies correct tier based on monthly referral count
```

#### Exclusion Rules
- Certain tests can be excluded from commission (e.g., emergency tests, discounted tests)
- Minimum bill amount threshold: commission only applies if invoice > PKR X
- Date-range rules: commission rates can have validity periods

### Commission Ledger (Per Doctor)
- Every transaction that generates commission is posted immediately on payment confirmation
- Ledger entries: Date | Patient | Tests | Bill Amount | Commission Rate | Commission Earned | Status
- Status: Pending (not yet paid out) / Paid / Disputed / Adjusted
- Running balance: total earned − total paid = outstanding

### Commission Settlement Flow
```
Admin opens Bulk Settlement Module
       ↓
Select doctors to settle (or select all with outstanding balance)
       ↓
System calculates total payout per doctor
       ↓
Admin reviews settlement summary
       ↓
Select payment method:
  - Bank transfer file (upload to bank portal)
  - Direct API transfer (if bank API integrated)
  - Manual cash/cheque (record manually)
       ↓
Confirm settlement
       ↓
System posts payment to each doctor's ledger
       ↓
Payment receipts generated and sent to doctors
       ↓
Full audit trail: who settled, when, total amount, individual breakdowns
```

### Doctor Account Statement
- Total referrals: count and revenue generated
- Commission earned: total and by period
- Payments received: history of all payouts
- Outstanding balance
- Downloadable PDF for doctor's own records

---

## 4. Insurance & Corporate Billing

### Insurance Billing Flow
1. Patient presents insurance card at registration
2. System verifies coverage (manual entry or API integration with insurer)
3. Applicable tests covered → system applies insurance pricing
4. Co-pay amount calculated and collected from patient
5. Claim submitted electronically (HL7 837 format or insurer-specific API)
6. Claim status tracked: Submitted → Acknowledged → Approved → Paid / Denied
7. Remittance advice (ERA) received → auto-posted to accounts receivable
8. Denied claims: flagged for review → re-submission workflow

### Corporate Account Billing
- Corporate clients (companies with employee health packages) billed monthly
- All employee visits tracked under corporate account
- Monthly consolidated invoice generated automatically
- Invoice sent to corporate HR/finance contact
- Payment tracked: invoice date, due date, payment received date
- Overdue corporate invoices escalated to admin

---

## 5. Multi-Branch Financial Consolidation

### Central Ledger Architecture
- Each branch has its own sub-ledger
- All sub-ledgers roll up to central enterprise ledger in real time
- Inter-branch transactions (e.g., sample referral from collection center to main lab) tracked with revenue split rules

### Consolidated Reports Available
- Enterprise daily revenue: total across all branches
- Branch comparison: revenue, patient volume, test volume per branch
- Revenue by test category across enterprise
- Revenue by referring doctor across enterprise
- Accounts receivable aging across enterprise
- Cash vs. non-cash collection ratio per branch

---

## 6. Financial Analytics & Reporting

### Daily Reports
- Daily cash collection summary (per receptionist, per branch)
- Daily revenue by payment method
- Daily test volume and revenue by category
- End-of-day reconciliation report

### Monthly Reports
- Monthly P&L summary (revenue vs. reagent costs vs. operational expenses)
- Monthly doctor commission report
- Monthly corporate billing summary
- Monthly insurance claims status report
- Monthly accounts receivable aging

### Test-Wise Profitability
- Revenue per test type
- Cost per test (reagent cost configured by admin)
- Gross margin per test
- Most profitable tests ranking
- Least profitable tests (candidates for price review)

### Referring Doctor Analytics
- Top doctors by referral volume
- Top doctors by revenue generated
- Doctor referral trend: month-over-month growth
- New vs. returning referring doctors

---

## 7. Expense Management
- Log operational expenses: reagents, consumables, utilities, staff costs
- Expense categories: configurable by admin
- Expense approval workflow: staff submits → admin approves
- Expense reports: daily, monthly, by category
- Budget vs. actual tracking per expense category

---

## 8. Audit & Compliance
- Every financial transaction has an immutable audit trail:
  - Who created it (user ID)
  - When (timestamp)
  - What (transaction type, amount)
  - Any modifications (original value preserved)
- Void/reversal workflow: transactions cannot be deleted, only voided with reason
- Void requires admin approval and is fully logged
- Financial audit bundle: exportable for tax authorities or regulatory inspections

---

## 9. Data Model Overview (Key Entities)

```
Patient Account
├── Invoices (1:many)
│   ├── Invoice Line Items (tests ordered)
│   ├── Payments (1:many per invoice)
│   └── Insurance Claims (1:many per invoice)
└── Balance (calculated field)

Doctor Account
├── Commission Entries (1:many — one per patient transaction)
├── Settlement Payments (1:many)
└── Outstanding Balance (calculated field)

Branch Ledger
├── Daily Revenue Summaries
├── Expense Records
└── Reconciliation Records

Enterprise Ledger
└── Consolidated from all Branch Ledgers
```

---

## 10. Security & Compliance
- All payment data encrypted at rest and in transit
- PCI-DSS compliance for card payment handling (card data never stored — tokenized)
- Financial data access strictly role-gated (receptionist sees only their transactions; admin sees branch; super admin sees all)
- Automated fraud detection: flag unusual patterns (e.g., large discounts, multiple refunds by same user)
- Segregation of duties: person who creates invoice cannot approve write-offs
