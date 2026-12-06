# Requirements: Phase 22, Front Desk (pages 28 to 37)

**Status:** Approved (user waived gates). User constraint: no payment gateway integration, no SMS or WhatsApp alerts.
Pages 29 to 32 were already built (registration, search, ordering, POS) and are unchanged except the order branch fix in Phase 19.

## Acceptance Criteria
- [x] 28 Desk overview: orders today, new patients, collected by method, open dues, waiting draws, reports ready.
- [x] 33 Receipt data with derived collection token (P-001 per branch per day), printable from the browser.
- [x] 34 Collection room queue (waiting tubes, priority order, wait times, average wait). Collect needs name and DOB confirmation.
- [x] 35 Report pickup: released reports only, held while dues are outstanding, recipient type and ID method logged, reprint logged.
- [x] 36 Dues terminal: split payments allocated oldest invoice first, no overpayment, card and wallet lines need a reference, atomic.
- [x] 37 Cash close with note denominations (PKR 10 to 5,000) and coins, total computed on the server, seal bag number format and uniqueness.

## Out of scope by instruction or by size
Payment gateways (card terminals, JazzCash and EasyPaisa APIs): amounts are keyed in by the cashier. SMS, WhatsApp and email delivery of reports. Not built: chair and room board with drag and drop, no-show handling, signature pad capture, delivery by PDF channels, refunds, petty cash, supervisor authentication, deposit task, POS batch reconciliation, clock-out coupling.
