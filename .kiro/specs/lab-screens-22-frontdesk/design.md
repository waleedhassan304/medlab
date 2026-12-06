# Design: Phase 22

**Status:** Approved. No new tables.

- `core/views_frontdesk.py`: dashboard, queue, receipt, ready reports, pickup, collect-dues. Branch from `resolve_branch`. Roles: Receptionist, Lab Admin, Super Admin.
- Token: derived from the order's position among the branch's orders of that day.
- Pickup state: stored as `AuditLog` rows (`report.pickup`, entity id = order id). shortcut: add `DiagnosticOrder.delivered_at` if pickup reporting is needed.
- `specimens/{id}/confirm_collection`: now only from PENDING_DRAW, records collector, moves the order to COLLECTED, receptionist must send `identity_verified`.
- `ReconciliationView.post` accepts `denominations` and `bag_number`; bag and notes are stored in `DailyCashClose.notes` as `[bag X]`. Cash close stays one per branch per day.
- Frontend: `FrontDeskDesk.jsx` mounted in the existing Desk Operations tab (replaces the hard-coded token cards).
