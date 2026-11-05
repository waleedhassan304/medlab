# Super Administrator — Complete System Flow

## Who Is This Role?
The Super Admin is the highest-authority user in the entire SaaS LIMS platform. This role owns the global configuration, multi-tenant architecture, financial rules engine, and enterprise-wide compliance posture. Typically assigned to the CTO, IT Director, or Founder of the laboratory chain.

---

## What They CAN Do

### 1. Enterprise Dashboard
- View real-time KPIs across ALL branches simultaneously: revenue, patient volume, TAT averages, rejection rates
- Switch between branches instantly via branch-selector dropdown
- Export consolidated reports (PDF/Excel) for board-level presentations
- Set custom KPI thresholds that trigger automated alerts

### 2. Multi-Branch & Franchise Management
- Create, activate, suspend, or permanently delete branch entities
- Push master test catalogs, SOPs, and pricing updates to all branches simultaneously
- Configure branch-specific overrides (local pricing, local tax rules)
- Monitor inter-branch sample referral traffic and associated revenue splits

### 3. Master Test Catalog Manager
- Create/edit/delete: Categories (departments), Profiles (panels), Analytes (individual tests)
- Set reference ranges stratified by age, sex, ethnicity
- Map tests to LOINC and SNOMED codes for EHR interoperability
- Define critical value thresholds and TAT targets per analyte
- Configure auto-verification rules per test type

### 4. RBAC & User Provisioning
- Create custom roles beyond the default set (e.g., "Senior Pathologist", "Finance Auditor")
- Define granular permission sets: read / write / delete / approve per module
- Assign users to specific branches or multi-branch access
- Enforce MFA, SSO (SAML/OAuth2), and password complexity policies
- Manage session timeout and concurrent login policies
- Execute "break-glass" emergency privilege escalation (fully logged)
- Deactivate or lock any user account instantly

### 5. Commission Rules Engine
- Define global commission templates: percentage-of-revenue or flat-fee per test/profile
- Assign commission structures to individual doctor profiles or doctor groups
- Set eligibility rules: minimum bill amount, excluded test categories, date ranges
- Configure tiered commission (e.g., higher % after X referrals/month)
- Audit all commission rule changes with before/after snapshots
- Compliance flag system: auto-warn if a rule structure resembles AKS/EKRA risk patterns

### 6. Financial Configuration
- Set global tax rates, discount policies, and insurance billing codes
- Configure payment gateway integrations (Stripe, JazzCash, EasyPaisa, bank APIs)
- Define bulk settlement schedules (daily/weekly/monthly auto-payout triggers)
- Set credit limits for B2B corporate clients
- Configure multi-currency support for international franchise operations

### 7. Interoperability & API Settings
- Manage HL7 v2.x and FHIR R4 endpoint configurations
- Connect external EMR/EHR systems (HIS integrations)
- Configure webhook endpoints for real-time event notifications
- Manage API keys, OAuth tokens, and rate limits for third-party integrations
- Monitor API health dashboards and error logs

### 8. Global Audit Log Viewer
- Unrestricted access to immutable audit logs across all branches
- Filter by: user, action type, module, date range, branch
- Export audit bundles for regulatory inspections (PHC, ISO 15189, HIPAA)
- Set up automated audit report delivery to compliance officers

### 9. System Configuration
- Configure SMS/WhatsApp/Email notification templates and triggers
- Manage IoT sensor integrations (cold-chain, environmental monitoring)
- Set data retention policies and automated archival schedules
- Configure backup frequency and disaster recovery parameters
- Manage white-label branding per franchise (logos, report headers, color themes)

### 10. AI/ML Module Management
- Enable/disable AI-assisted result flagging per branch
- Configure ML model thresholds for delta-check sensitivity
- Review AI audit trails for diagnostic decision support actions

---

## What They CANNOT Do
- Directly enter or modify patient clinical results (preserves data integrity chain)
- Perform bench-level sample accessioning (operational separation)
- Override a pathologist's verified result without creating a full audit trail requiring secondary approval
- Delete audit log entries (immutable by design — even Super Admin cannot purge logs)
- Access patient PHI beyond what is necessary for system configuration (PHI access is logged and flagged)

---

## Login & Session Flow
1. Navigate to `/admin` portal
2. Enter email + password
3. MFA prompt (TOTP app or SMS OTP)
4. On success: land on Global Enterprise Dashboard
5. Session timeout: 30 minutes of inactivity (configurable)
6. All login attempts (success/failure) logged with IP, device fingerprint, timestamp
7. Failed login lockout: 5 attempts → 15-minute lockout → admin alert sent

---

## Scalability Considerations
- Role definitions stored in a permissions microservice, not hardcoded
- Commission rules engine uses a rule-evaluation DSL (domain-specific language) for complex logic
- Audit logs written to append-only storage (e.g., AWS S3 with Object Lock or Azure Immutable Blob)
- All configuration changes are versioned — rollback to any previous state within 90 days
