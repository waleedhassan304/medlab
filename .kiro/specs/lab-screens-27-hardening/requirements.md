# Requirements: Phase 27, Hardening and form-level browser tests

**Status:** Approved (user waived gates). No new screens. Closes the risks carried forward from phase 26.

- [x] Order, barcode and invoice numbers can no longer collide (derived from the order's primary key, retried on conflict).
- [x] MR numbers can no longer collide after a patient is deleted (found by the first form-level browser test: registering a patient at the front desk returned HTTP 500 because three places built the number from a row count).
- [x] Doctors and patients no longer receive `max_discount_percentage`.
- [x] Dead duplicate seed command removed (the `core` command is the one Django runs).
- [x] Browser tests that type into data-changing forms: super admin adds a user, lab admin adds an inventory lot, doctor sends an electronic order, patient registers from the sign-in screen and signs in, front desk registers a patient and issues an order, user saves display preferences, wrong password shows no hint.

Not done: forms for signing a report, closing the cash drawer, B2B payment, QC entry and the rider app are covered by API tests and `tests/e2e_lifecycle.py` only.
