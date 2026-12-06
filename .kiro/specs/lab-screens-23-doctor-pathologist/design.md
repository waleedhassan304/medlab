# Design: Phase 23

**Status:** Approved

- Schema: `DiagnosticOrder.narrative_report` (text). No other change.
- `core/views_clinician.py`: doctor dashboard, roster, analytics, ZIP, statement PDF, pathologist queue, critical log, profile and signature upload.
- `core/views.py`: `sign_report` rewrite, `narrative`, `report_pdf` (doctor and patient only after release), `results/trend`, doctor forced as referrer in order creation.
- Signing credential: the user's account password (no new PIN table). shortcut: add a separate signing PIN or certificate when MFA lands in phase 25.
- `pdf_generator.py`: signer name and registration come from `Result.verified_by`, narrative block added.
- Frontend: `DoctorPortal.jsx` and `PathologistWorkstation.jsx` rewritten. `signReport` removed from `api.js`, `signOrder` added.
