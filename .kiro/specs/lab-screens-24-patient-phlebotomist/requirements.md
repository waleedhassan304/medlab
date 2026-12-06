# Requirements: Phase 24, Patient and Phlebotomist (pages 44 to 48, 53, 54)

**Status:** Approved (user waived gates). Constraint: no SMS, WhatsApp or payment gateway.

## Acceptance Criteria
- [x] 44 Patient home: reports available, results outside range, orders in progress, next home visit.
- [x] 45 Self registration (rate limited, password validated, role forced to PATIENT) and home sampling booking: 1 hour slots 07:00 to 18:00, 2 hours to 14 days ahead, capacity 3 per hour per branch, home fee PKR 300 waived above PKR 3,000 of tests, pay at the door.
- [x] 46 Tracking: status and last rider position, polling every 15 seconds. Position is shown only while the rider is on the way or on site. No ETA.
- [x] 47 Report vault of released reports only, PDF, and a 48 hour signed share link a doctor can open without an account.
- [x] 48 Biomarker trends from released results with Improving, Worsening, Stable or First result against the reference range.
- [x] 53 Phlebotomist today list, start trip, arrive, live position, cancel visit with reason, Open in Maps link.
- [x] 54 Bedside collection: patient identity confirmation, scan every tube barcode, transport temperature (outside 2 to 8 C logs an incident).
- [x] Front desk can assign a phlebotomist to each home visit (page 34).
- [x] Cancelled or failed home visits void the invoice so they do not stay in the dues ledger.

## Out of scope
Geo-fence coverage polygons, rider capacity and routing, ETA, sample refusal refunds, difficult draw attempt counting, guardian rules for minors, patient advisory engine, family accounts, appointment reminders by SMS, phone or email verification at registration (shortcut, see handoff).
