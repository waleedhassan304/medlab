# Requirements: Phase 21, Technician Bench (pages 19 to 27)

**Status:** Approved (user waived gates). Source: `lab_screen_specifications.md` lines 1207 to 1669.

## Acceptance Criteria
- [x] 19 Clock in within 30 min before to 60 min after rostered start, late after 5 min grace. Outside window refused.
- [x] 20 Shift dashboard: awaiting accession, on bench, STAT queue with minutes left, unnotified criticals, QC today and open rejects.
- [x] 21 Accession by barcode or list with a tube condition check. Wrong state 409. Older than 24 h needs override.
- [x] 22 Worklist: branch scoped, STAT first, elapsed against target TAT, state (results pending or ready).
- [x] 23 Result entry saves reference range, abnormal and critical flags, delta check (409 until sample identity confirmed).
- [x] 24 QC run evaluated with Westgard rules (1_2s warn, 1_3s, 2_2s, R_4s, 4_1s, 10_x reject). A rejected run locks the analyte level until a corrective action is logged.
- [x] 25 Reject with reason code and automatic redraw request (new pending specimen on the same order).
- [x] 26 Clock out needs handover notes, no QC reject without corrective action, and no unnotified critical unless explicitly handed over.
- [x] 27 Critical value notification record with read-back confirmation for phone and in-person.

## Out of scope (not built)
Admin approval of late clock-in, kiosk PIN and offline clock-in sync, per-analyte stability limits, manual smear workflow, batch auto-approve of normal ranges, plausibility rules (Hct and MCHC), AMR limits, QC target management and monthly QC book PDF, L-J chart drawing, SMS to patient on rejection, 30 minute SLA timer for criticals.
