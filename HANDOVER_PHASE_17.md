# Phase 17 Handover: Patient Diagnostic & Invoicing History, Per-Test Line Item Discounts & Administrator Discount Ceilings

## 1. Executive Summary
In Phase 17, MedLab LIMS was upgraded with complete patient diagnostic and billing history views, line-item per-test discounts at the POS intake cart, and administrator-controlled discount percentage ceilings with strict server-side and client-side RBAC policy enforcement.

All capabilities are 100% compliant with **`D:\Lab software\lab_screen_specifications.md`** (Pages 1-6, Pages 7-12, Pages 19-24, and Pages 49-54).

---

## 2. Implemented Features & Technical Details

### A. Patient Records, Invoicing & Diagnostic Test Reports History
- **Backend History Endpoint:**
  - `core/views.py`: Added `@action(detail=True, methods=['get']) def history(self, request, pk=None)` to `PatientViewSet` (`GET /api/patients/<id>/history/`).
  - Serializes:
    - Complete patient demographic data.
    - Financial summary: Total Charged Billed, Total Paid, and Outstanding Balance / Dues across all orders.
    - Full list of past Diagnostic Orders with:
      - `order_number`, timestamp, priority, and clinical status.
      - Invoices with gross amount, discount amount, net amount, paid amount, and payment status (`is_fully_paid`).
      - Tests performed (`order_items_json` or `profiles_details`) with individual fees and discounts.
      - Full laboratory findings (specimens, barcodes, analytes, measured values, reference intervals, abnormal/critical flags, pathologist digital signatures).
- **Frontend History Interface (`FrontDeskWorkstation.jsx`):**
  - **Quick Access**: Added **`[📋 View History & Reports]`** button directly on the active patient banner in Tab 1 (POS).
  - **Recent Patients Quick Picker**: Added a collapsible **`[Browse Patients]`** directory drawer directly under the search bar.
  - **Dedicated Workstation Tab**: Added Tab 4 **"Patient Records & History"** with live search filtering, patient directory selection, cumulative billing ribbon, and expandable diagnostic findings table.
  - **Official Printable Report Modal**: Full laboratory report with header, patient demographics, analyte findings, invoice status, and tamper-proof SHA-256 / QR verification code (`MED-7K9A-3M2W`).

### B. Per-Test Line-Item Discounts in POS Cart
- **Line-Item Pricing & Cart Controls:**
  - Upgraded selected tests cart in `FrontDeskWorkstation.jsx` to support per-test discount percentages.
  - Added dedicated columns: **Standard Fee (PKR)**, **Disc % (Limit)**, **Disc (PKR)**, and **Net Fee (PKR)**.
  - Each item dynamically computes its net price: `Net = Standard Price - (Standard Price * Disc% / 100)`.
  - Supports optional additional order-level bill discount on top of line-item discounts.
  - Checkout box displays full transparency: Gross Tests Total, Line-Item Test Discounts, Additional Bill Discount, Total Discount Saved, and Net Payable.

### C. Administrator Max Discount Percentage Policy Ceilings
- **Database Schema:**
  - `apps/catalog/models.py`: Added `max_discount_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=20.00)` to `Profile`.
  - `apps/clinical/models.py`: Added `order_items_json = models.JSONField(default=list, blank=True)` to `DiagnosticOrder` for complete line-item pricing audit trails.
  - Applied migrations: `catalog.0002_profile_max_discount_percentage` and `clinical.0002_diagnosticorder_order_items_json_and_more`.
- **Policy Control Interfaces:**
  - `LabAdminDashboard.jsx`: Added **"Page 15: Discount Limits & Pricing Policy"** subtab where Lab Admin sets the maximum discount percentage for every test profile and locks the policy with a single click.
  - `SuperAdminDashboard.jsx`: Updated **"Master Test Catalog & Standard Reference Registry"** to allow Super Admin to configure and lock discount percentage ceilings enterprise-wide.
  - Backed by `POST /api/profiles/<id>/update_discount_policy/`.
- **Strict Policy Enforcement:**
  - **Frontend Enforcement**: Number inputs clamp to `max={t.max_discount_percentage}` and display alert banner: *"Policy Ceiling Enforced: Maximum permitted discount for [Test] is X% as set by Lab Administration"*.
  - **Backend Enforcement**: `create_order_with_billing` verifies every line item against `prof.max_discount_percentage`. If a request attempts to exceed the ceiling, it is immediately rejected with HTTP 400 Bad Request:
    ```json
    {"error": "Discount of 25.0% on test 'Complete Blood Count (CBC with ESR)' exceeds the maximum allowed limit of 12.00% set by administrator."}
    ```

---

## 3. Automated Verification Results

| Test Case | Method / Endpoint | Result |
| :--- | :--- | :--- |
| **All 62 System Components** | `python tests/run_e2e_verification.py` | **100% Passed** |
| **All 10 User Roles End-to-End** | `python tests/test_all_roles_end_to_end.py` | **100% Passed** |
| **All 60 Screen Specifications** | `python tests/test_screen_specifications_e2e.py` | **100% Passed** |
| **Patients List & Search** | `GET /api/patients/search/` | **200 OK (22 patients returned)** |
| **Patient Diagnostic & Billing History** | `GET /api/patients/<id>/history/` | **200 OK (Full orders, invoices, and analyte findings)** |
| **Policy Ceiling Update** | `POST /api/profiles/1/update_discount_policy/` | **200 OK (CBC locked to 12.0%)** |
| **Policy Violation Rejection** | `POST /api/orders/create_order_with_billing/` | **400 Bad Request (Blocked exceeding 25% discount)** |
| **Compliant Per-Test Order Intake** | `POST /api/orders/create_order_with_billing/` | **201 Created (ORD-2026-10011, items stored)** |

