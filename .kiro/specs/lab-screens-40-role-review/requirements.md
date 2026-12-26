# Phase 40: per-role review

Gates auto-approved per the standing instruction. Findings came from four read-only audits (phlebotomist, doctor, patient, super admin and pathologist).

## Fixed
- Patients and doctors: patient search no longer finds other people's records; unreleased results are hidden in /orders/, /results/ and trends.
- Doctors: cannot edit or delete orders; e-orders take no payment, discount, agent or patient id; age required; family members sharing a phone are matched by name; existing records are not overwritten; commissions and roster flags count released orders only.
- Front desk: a self-registered portal account is never offered as a name and phone duplicate (account capture).
- Phlebotomist: home-visit tubes leave the desk queue and the desk cannot collect them; rider collection writes custody events; phone shown; visit can be cancelled before starting; GPS errors shown; no generic specimen edits.
- Patient: slots past 14 days are not offered; slot capacity cannot be bypassed with seconds; cancelled bookings leave billing; rejected tubes leave trends.
- Super Admin: test create sends cost and max discount; P&L headers match columns and include inactive branches; branches cannot be deleted; users with orders or commissions cannot be deleted; one active commission rule per doctor, rate 0 to 100; staff need a branch.
- HL7: never overwrites signed results or closed orders, applies reference, critical and delta rules, no name guessing, 422 when nothing is stored.
- Pathologist and technician: critical list shows patient, MR, order and doctor.

## Not done
- Failed home visit reason on the desk board (needs a field), cash taken at the door, audit log paging, identity check for phlebotomist in-lab collection.
