# Phase 37: flow fixes (bench, verification, payment)

Gates auto-approved per the standing instruction "continue and auto approve requirements design and tasks".

## Requirements
1. verify_order works only for ORDERED, COLLECTED or IN_PROCESS orders whose live tubes are at the bench and whose results are all entered.
2. A redraw tube accessioned at the bench gets blank result rows. Rejected tubes are ignored by verify, sign, PDF, queues and critical lists.
3. The worklist lists only open orders and can be limited to "my work".
4. A pathologist can return a verified order to the bench with a reason; the technician sees it.
5. Payment cannot exceed the net bill; the front desk cash field defaults to the full amount (was a fixed 2000).
6. Technician and pathologist screen errors show correctly; a saved narrative is not wiped on reopen.

## Design
Guards and one new action `return_to_bench` in core/views.py. No migration (reason is stored in AuditLog `order.return`).

## Tasks
- [x] Backend guards and action
- [x] UI
- [x] Targeted tests (apps.clinical.test_flow37)
