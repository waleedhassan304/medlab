# Design: Phase 21

**Status:** Approved

- Model: `compliance.CriticalNotification` (result FK, notified_user FK null, recipient_name, notified_by FK, method, read_back_confirmed, created_at). `recipient_name` added to the planned fields because the referring doctor may be free text.
- Pure logic: `apps/compliance/westgard.py`, `apps/clinical/result_rules.py` (reference interval choice, critical limits, delta against the patient's earlier result inside the analyte's time window).
- Views: `core/views_bench.py` (shift, clock in and out, worklist, dashboard). Actions on existing ViewSets in `core/views.py`: `specimens/{id}/accession|reject`, `specimens/lookup`, `results/{id}/enter|notify_critical`, `results/critical`, `qc-runs/record|{id}/corrective_action`.
- Roles: BENCH (technician, technologist) plus Lab Admin and Super Admin. Branch scoped through `BranchScopedMixin`. Phlebotomist may reject at the bedside.
- Frontend: `TechnicianWorkstation.jsx` rewritten (tabs for pages 19 to 27).
