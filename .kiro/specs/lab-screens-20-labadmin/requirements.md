# Requirements: Phase 20, Lab Admin Flows (pages 8 to 18)

**Spec ID:** lab-screens-20-labadmin
**Status:** Approved (user waived gates)
**Source:** `lab_screen_specifications.md` lines 668 to 1206, `lab-screens-gap-audit.md`

## Summary
Make every Lab Admin button on pages 8 to 18 work against the API, branch scoped, with the minimum new schema. Dead buttons to fix: Publish New Weekly Roster (9), Download PHC Audit Bundle (16), Generate Vendor Purchase Order (17).

## Acceptance Criteria
- [ ] 8 Branch dashboard: live branch figures (orders today, pending, verified, critical, collected, dues, staff on shift) for the caller's branch.
- [ ] 9 Shift builder: week grid, add, edit and delete shifts, publish week. Server rejects overlap, rest under 12 h, more than 48 h per ISO week, more than 6 consecutive days. Audit entry on publish.
- [ ] 10 Technician activity: per staff and date range: shifts, clock in and out, results entered, specimens rejected, QC runs.
- [ ] 11 Reconciliation: expected cash (cash payments of the day for the branch), counted cash entry, variance, close the day once. Variance over PKR 100 auto-creates an incident.
- [ ] 12 Dues ledger: open invoices with aging buckets (0-15, 16-30, 31-60, over 60), grouped by patient, and "collect payment" that records a Payment and updates paid and dues on the invoice.
- [ ] 13 Commission ledger: existing list plus monthly summary and per-doctor totals, settle one entry (exists).
- [ ] 14 Bulk payout: select unsettled entries, create a batch with reference, mark them settled together, download a batch CSV. Atomic.
- [ ] 15 Analytics: per profile volume, revenue and average discount for a date range, top and bottom five.
- [ ] 16 PHC hub: readiness computed from facts we hold (branch licence expiry, staff council registrations, QC in control rate, open incidents), status Compliant, At risk (30 days) or Non-compliant, downloadable bundle (JSON).
- [ ] 17 Inventory: list items with low-stock and expiry flags, add item, receive stock, record consumption, generate purchase order suggestion (CSV).
- [ ] 18 Incidents: list with metrics, create, add root cause and CAPA, resolve (requires root cause and CAPA), filter by severity.
- [ ] All endpoints enforce roles (Lab Admin and Super Admin, Finance where noted) and branch scope. Out-of-branch ids return 404.
- [ ] One test per new behaviour. Seed data for inventory and one closed day is idempotent.
- [ ] `docs/DB_SCHEMA.md`, `docs/SEED_DATA.md`, handoff, gap audit updated.

## Out of Scope (recorded as gaps, not silently dropped)
Shift swap workflow (page 9), automatic reminders and write-offs (page 12), disputes (13), evidence upload with validity windows (16), FEFO lot engine, analyzer consumption and cold-chain sensors (17), automatic incident sources and SLA timers (18), refunds and petty cash in reconciliation (11), opening float. These need models the spec describes in depth. Add after pilot feedback.

## Assumptions
1. One cash close per branch per day (no per-counter split).
2. Inventory item is one row per lot (name, lot, expiry), no separate Lot table.
3. A payout batch is created and completed in one call (no approval step), authorised for Lab Admin, Finance and Super Admin.
4. Collecting dues allowed for Lab Admin, Finance and Receptionist (page 36 reuses it).
5. Branch scope as in Phase 19 (`assigned_branch`; Super Admin sees all).
