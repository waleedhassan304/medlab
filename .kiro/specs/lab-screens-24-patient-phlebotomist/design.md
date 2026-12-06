# Design: Phase 24

**Status:** Approved

- Schema: `clinical.HomeCollectionRequest` (patient, branch, order 1:1, address, scheduled_slot, phlebotomist, status, latitude, longitude, location_updated_at, created_at). `branch` and `order` and `location_updated_at` were added to the planned fields because scoping, billing and staleness need them.
- `core/views_patient.py`: all patient, dispatch and rider endpoints. Booking creates a normal order, one pending tube per profile with pending results, and an invoice with the full amount as dues.
- Share link: Django `signing` with a 48 hour max age. Nothing stored.
- Biomarker tolerance: 2 percent (shortcut, per analyte variation later).
- Seed: a `patient` login linked to MR-004525 (has a released troponin report).
- Frontend: `PatientPortal.jsx`, `PhlebotomistWorkstation.jsx` rewritten, `PatientRegisterForm.jsx` and a Patient quick login on the sign-in screen, Home Visits tab in `FrontDeskDesk.jsx`.
