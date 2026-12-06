# Design: Phase 20, Lab Admin Flows

**Status:** Approved

## Database Changes (generated migrations only)
- `finance.PayoutBatch`: reference (unique), created_by FK User, total_amount, entry_count, created_at. `DoctorCommissionEntry.payout_batch` nullable FK (SET_NULL).
- `finance.DailyCashClose`: branch FK, business_date, expected_amount, counted_amount, variance, notes, closed_by FK User, closed_at. Unique (branch, business_date).
- `compliance.InventoryItem`: branch FK, name, sku, lot_number, unit, quantity (Decimal), reorder_level, expiry_date null, requires_cold_chain, created_at. Unique (branch, sku, lot_number).
- No change to ShiftRoster, Invoice, Payment, AdverseIncident (`resolved_at` not added; resolution uses `is_resolved`).

## API (all in `core/views.py`, routes in `core/urls.py`, roles via `RoleAccess`, scope via `BranchScopedMixin`)
Endpoint | Roles | Notes
---|---|---
`GET /branch-dashboard/` | LAB_ADMIN, SUPER | caller branch (Super: `?branch=`)
`shifts/` CRUD (existing) | write LAB_ADMIN, SUPER | `validate()` rules in `apps/shifts/rules.py`; `GET shifts/week/?start=YYYY-MM-DD`; `POST shifts/publish_week/`
`GET /reports/technician-activity/?from&to&user` | LAB_ADMIN, SUPER |
`GET /finance/reconciliation/?date=`; `POST` to close | LAB_ADMIN, FINANCE, SUPER | expected = sum Payment.amount with method CASH created that date for branch
`GET /finance/dues/` | LAB_ADMIN, FINANCE, SUPER, RECEPTIONIST | invoices with dues_amount > 0, buckets by age, grouped by patient
`POST invoices/{id}/collect/` | LAB_ADMIN, FINANCE, SUPER, RECEPTIONIST | validates 0 < amount <= dues, atomic, audit
`GET commissions/summary/` | LAB_ADMIN, FINANCE, SUPER | per doctor and month totals
`payout-batches/` GET, POST create from `entry_ids`; `GET payout-batches/{id}/export/` CSV | LAB_ADMIN, FINANCE, SUPER |
`GET /reports/test-analytics/?from&to` | LAB_ADMIN, SUPER | per profile
`GET /reports/phc-readiness/` and `/export/` | LAB_ADMIN, SUPER |
`inventory/` CRUD, `POST inventory/{id}/receive/`, `POST inventory/{id}/consume/`, `GET inventory/purchase-order/` (CSV) | LAB_ADMIN, SUPER; read: bench roles |
`incidents/` (existing) + `POST incidents/{id}/resolve/` | write LAB_ADMIN, SUPER, bench | resolve needs root_cause_analysis and capa_plan

Shift rules (`apps/shifts/rules.py`): shift hours from type (MORNING 07-15, EVENING 15-23, NIGHT 23-07 next day, CUSTOM rejected without times so not offered in UI). Checks against the same staff's other shifts within +-7 days: overlap, rest gap under 12 h, ISO-week hours over 48, run of consecutive days over 6.

All state changes call `log_action`.

## Frontend
`LabAdminDashboard.jsx` rewritten with tabs: Page 8, 9, 10, 11, 12, 13 and 14 (one tab), 15, 16, 17, 18, plus existing discount policy tab. Functions added to `api.js`. No `alert()`.

## Seed
`seed_lab_admin` block in `core/management/commands/seed_data.py` (function in same file to match the existing pattern): inventory items (some low, one near expiry, one cold chain), one closed day for yesterday, one resolved incident. Idempotent via get_or_create.

## Tests
`apps/shifts/test_rules.py` (rules), `apps/finance/test_finance.py` (collect, reconcile, payout batch atomic and idempotent), `apps/compliance/test_inventory.py` (receive, consume, low stock, PO), plus role cases.
