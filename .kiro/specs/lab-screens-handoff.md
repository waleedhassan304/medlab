
## Phase 29

Backend and frontend done: derived analytes, auto-verify, change reason, rejection email, duplicate check, QC chart, patient billing and documents, branch switcher. 176 Django tests, 38 lifecycle checks, 12 form scenarios pass. Next: compliance hub, finance, specimen custody, interop.

## Phase 30

Compliance hub done (equipment and calibration lockout, SOP read receipts, credentials, PHC bundle ZIP). Derived rows no longer need a change reason. 183 Django tests pass. Not built: temperature sensors, training records, credential uploads. Next: finance (expenses, agents, refunds), specimen custody, FHIR, custom roles, webhooks.

## Phase 31

Shift-based assignment and automatic handover (see lab-screens-31-shift-assignment). 188 Django tests, 39 lifecycle checks, 12 form scenarios pass.

## Phase 32

Navigation redesign. Top-right account menu (AccountMenu.jsx): workstation switch for roles with more than one, Account & Security, QR verify, system status and offline buffer, Sign Out. Left panel (SideNav.jsx) shows only the open workstation's sections; each workstation registers its tabs with useSideNav and hides its own tab bar. Front desk nests Desk Operations sub-pages under that item. tests/ui click_through.mjs and forms.mjs now go through the menu.

## Phase 33

Finance operations done (see lab-screens-33-finance-ops). Remaining: inventory vendors, specimen chain of custody and aliquots, FHIR read endpoints, custom roles, signed webhooks, compliance extras (temperature sensors, training, credential uploads).

## Phase 34

Specimen custody, aliquots, storage and disposal done. Remaining: inventory vendors, FHIR read endpoints, custom roles, signed webhooks, compliance extras (temperature sensors, training, credential uploads).

## Phase 35

Lab Admin can create users (any role except Super Admin, always in their own branch) and add tests, prices and result parameters. A new test must carry its maximum discount (0 to 100). Server now enforces: price from the catalogue, per-test ceiling (including 0 = no discount), amount ceiling, and a combined ceiling for bill-level discounts. Front desk shows the ceiling and caps the extra discount. Known limit: the catalogue is global, so a Lab Admin price change applies to every branch.

## Phase 36

Cost price per test and a profit overview. Lab Admin tabs reduced to Overview (branch KPIs plus profit by test with drill-down), Shifts, Tech Activity, Money (Dues, Commissions and payouts, Cash reconciliation, Expenses/refunds/agents), PHC Compliance, Inventory, Incidents, Staff Users, Tests and Prices. The old Analytics and Discount Policy tab bodies are unreachable and can be deleted. Refunds are not deducted from profit.
