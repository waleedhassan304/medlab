# Design: DEP Screens, Phase 2: Identity, roles and onboarding

**Spec ID:** dep-screens-02-identity-roles
**Date:** 2026-10-29
**Status:** Draft

## Overview

Backend first, then three screens. Requirements: #[[file:.kiro/specs/dep-screens-02-identity-roles/requirements.md]]. All open questions took their defaults, except mobile (SMS or WhatsApp) codes, which you deferred: codes go by email only, and no mobile channel code is written.

Four pieces:

1. **Role catalog.** One table in code (`ROLE_CATALOG`) defines every role, its level, whether it needs vetting or MFA, and its capabilities. A `post_migrate` step turns it into Django groups and permissions, so the groups are never empty and never drift from code.
2. **Role context fix.** Scoped roles stop writing to global groups, `request.user_roles` is computed from real role rows plus the token's `active_role`, and a user can switch role.
3. **People and trust data, and one policy function.** Date of birth, status, families, children, consents, vetting, applications, invitations and conflicts, plus `policy.check()` that every later phase calls for age, guardian, vetting and conflict rules.
4. **Auth flows and Pages 6, 13, 15**, plus seed data for every scenario.

## Baseline (measured before any change)

Command (the only one that works here; plain `pytest` in the container points at PgBouncer, which has no test database):

`docker compose exec -T web pytest --ds=dep.settings.testing --create-db <paths>`

Scope `apps/identity apps/rbac tests apps/core`: **449 passed, 18 failed, 30 errors**.

| Known failure | Count | Cause | Phase 2 action |
| --- | --- | --- | --- |
| `test_brand_team.py` setup errors | 30 | Fixture creates `User` without `organization` (NOT NULL) | Leave; unrelated legacy "brand team" feature. Reported at the end. |
| `test_auth_register.py` | 3 | Tests expect the old payload and a different error shape | Rewritten with the new register contract |
| `test_auth_refresh.py` | 3 | Cookie and refresh-token assertions | Re-check after the token changes; fix only if caused by this area |
| `test_rbac_api_integration.py`, `test_integration_grant_flow.py` | 4 and 1 | HTTP 403 where 200 or 201 expected | Investigated first: probably the global-group versus scoped-role mismatch this phase fixes |
| `test_factory_properties.py` ("consumer"), `test_structure.py` (catalog serializers) | 1 and 1 | Stale expectations | Leave; unrelated |

Rule for the work: no test that passes today may start failing without a written reason.

## Key decisions

| Decision | Choice | Why | Rejected |
| --- | --- | --- | --- |
| Where roles live | Django `Group` per role, with `UserOrganizationRole` for scope (existing mechanism) | Reuses `HasMinimumRole`, `PermissionEngine`, custom roles, admin tooling | A new roles table (duplicates all of it) |
| What a group means | A group means "holds this role **platform-wide**". Scoped roles (inside one organisation) never touch groups. | Fixes the leak in `assign_role` and `revoke_role`; keeps the existing admin bypass meaning | Keeping the global write (breaks isolation of a parent's and an expert's workspaces) |
| Permission codenames | `rbac.<capability>`, backed by one unmanaged model `rbac.Capability` whose `Meta.permissions` come from the catalog | `PermissionEngine` formats `app_label.codename`; the old matrix used app labels that do not exist (`courses`, `assessments`) so it could never be attached | Real permissions on future domain models (those apps do not exist yet) |
| Active role | Claim `active_role` in the access token, validated against held roles on each request | One sign-in, separate workspaces, no extra session store | Server session for the active role (breaks stateless JWT and mobile) |
| New models | In the existing `identity` app, in new modules (`models_family.py`, `models_trust.py`, `models_security.py`) imported at the bottom of `models.py` | No `INSTALLED_APPS` edit (`dep/settings/base.py` stays untouched) | Two new Django apps (needs a settings edit) |
| Children under 13 | `ChildProfile` rows inside a `Family`, never a `User` | `create_user` needs an email; a child never signs in | A `User` with a fake email |
| Teen 13 to 16 | A normal `User` (learner) linked to a `ChildProfile` by `linked_user` | Page 29 and 60 treat Zara as a linked independent account | A separate teen role |
| Rules for minors, conflicts, vetting | One module, `apps/rbac/policy.py`, returning a `Decision` with a reason code | Later phases call it instead of copying rules | Checks scattered in views |
| Sign-in lookup | Helper `resolve_user(identifier)` (email, username, then normalised mobile) with checks in the view | No `AUTHENTICATION_BACKENDS` change (settings untouched) | A custom auth backend |
| Mobile and email codes | `LoginCode` model, 6 digits, hashed, 10 minutes, 5 attempts, email only | Matches your decision to skip mobile | SMS or WhatsApp now |
| Layout of the shell | Route groups: root layout (html, fonts, provider), `(public)` (full header and footer), `(focused)` (minimal header for Pages 6 and the sign-up forms) | Page 6 has its own small header ("Already a member? Sign in / Back to home") | Hiding the header by pathname in a client component |
| Seeds | New functions in the app code using real models, registered in `seed_data`; old migration seeds untouched | The old registry runs historical migration functions against current models, which is fragile | Editing applied migrations (forbidden) |

## Architecture

```
apps/rbac/
  constants.py           ROLE_CATALOG (RoleSpec per role); ROLE_HIERARCHY, VALID_ROLE_NAMES, PERMISSION_MATRIX derived
  models.py              + Capability (unmanaged, permissions from catalog); partial unique (user, group) where brand_account IS NULL
  sync.py                sync_roles(): groups + group.permissions from the catalog (idempotent)
  apps.py                post_migrate hook calls sync_roles() after permissions exist
  services.py            assign_role / revoke_role / get_user_roles / copy_permissions fixed (see Role context)
  middleware.py          user_roles from role rows and active_role claim
  policy.py              check(), Decision, PolicyDenied, public_identity()
  migrations/0005_*      auto: Capability, constraint, role choices
apps/identity/
  models.py              + User fields, helpers; BrandAccount.org_kind; imports new model modules
  models_family.py       Family, FamilyMembership, ChildProfile, ConsentSettings
  models_trust.py        VettingCheck, ProfessionalProfile, ExpertApplication, TeacherApplication,
                         OrganisationInterest, ConflictDeclaration, Invitation
  models_security.py     LoginCode, NotificationPreference, DataRequest
  services/              identifiers.py (resolve_user, normalise_phone), codes.py (LoginCode), onboarding.py (door flows),
                         roles.py (add_role, switch_role), age.py (age, bands)
  serializers_auth.py    new serializers (kept out of the 14 KB serializers.py)
  views_auth.py          new views (kept out of the 40 KB views.py)
  views.py, serializers.py, auth_urls.py, urls.py   small edits only (login, register, wiring)
  tasks.py               + send_login_code_email
  seeds.py, seed_data/   sample people as plain data + idempotent seeder
  checks.py              + production check for the default admin password
apps/core/management/commands/seed_data.py   + callable seeds, production guard
frontend/src/...         see Frontend
```

Request flow for a role-scoped call: `OnboardingGateMiddleware` authenticates the JWT (already does) then `TenantScopeMiddleware`, then `RBACMiddleware`, which sets `request.brand_account` and `request.user_roles` from the claims; DRF permission classes read those.

## Data Models

All new models extend `BaseModel` (UUID key, timestamps, soft delete). Migrations are generated, never written by hand.

### User and BrandAccount changes (`apps/identity/models.py`, approved high-risk file)

| Field | Type | Notes |
| --- | --- | --- |
| `User.date_of_birth` | Date, null | Never serialised to anyone but the owner; others see `age_band` |
| `User.status` | choice: `active`, `invited`, `pending_vetting`, `paused`, `suspended`; default `active` | Drives sign-in refusals |
| `User.preferred_language` | choice `en ur fr de`, default `en` | Used by emails and the language redirect later |
| `User.role` | choices widened to every catalog role | Stays as the **primary role** and the default `active_role` |
| `BrandAccount.org_kind` | choice `employer sponsor school`, null | Sub-type for organisation users |

Helpers on `User`: `age()`, `age_band()` returning `under_13`, `13_16`, `17_plus` (the safeguarding bands) and `content_band()` for `5_7 8_10 11_13 14_16`. Existing users keep `date_of_birth = NULL`, which is treated as an adult for old accounts only (flagged in Risks).

### Role catalog (`apps/rbac/constants.py`)

`RoleSpec(name, level, kind, scope, self_service, needs_vetting, mfa_required, capabilities)`.

| Role | Level | Scope | Self-service | Vetting | MFA | Capabilities (all `rbac.<name>`) |
| --- | --- | --- | --- | --- | --- | --- |
| learner | 10 | platform | yes (13+) | no | no | view_own_learning, submit_work, join_adult_community, appear_on_leaderboard |
| parent | 15 | platform | yes | no | no | manage_family, approve_child_work, manage_child_consents, view_child_progress, manage_teacher_access |
| org_employer, org_sponsor, org_school | 20 | organisation | no (interest form first) | admin approval | no | search_candidates / fund_scholarships / manage_school_cohorts, invite_coordinators |
| teacher | 30 | platform | yes (application) | yes (4 checks) | yes | manage_classes, view_class_progress, set_tasks, approve_schoolwork |
| expert_assessor | 40 | platform | yes (application) | yes (5 gates) | yes | assess_work |
| expert_verifier | 42 | platform | yes (application) | yes | yes | verify_work, sign_off_levels |
| expert_mentor, expert_consultant | 40 | platform | yes (application) | yes | yes | mentor_learners / offer_consultancy |
| expert_contributor | 40 | platform | yes (application) | yes | yes | propose_content, review_curriculum |
| coordinator | 50 | organisation or platform | **no, invitation only** | no | yes | manage_cohort, match_experts, view_review_quality |
| vetting_admin, scholarship_admin, content_manager, payments_admin | 70 | platform | no | no | yes | manage_vetting / manage_scholarships / manage_catalog / manage_billing |
| safeguarding_lead | 80 | platform | no | no | yes | view_safeguarding_cases, manage_safeguarding_cases |
| admin | 100 | platform | no | no | yes | every capability, plus manage_users_and_roles, grant_staff_roles |

`sync_roles()` runs on `post_migrate` (after Django has created the `rbac.Capability` permissions): it creates every group and sets `group.permissions` to that role's capabilities. It is idempotent and never removes custom groups. `PERMISSION_MATRIX` and `ROLE_HIERARCHY` become derived views, so `/api/v1/rbac/roles/` and `/me/` tell the truth. Existing rows stay valid (`learner`, `teacher`, `admin` keep their names and levels).

`UserOrganizationRole` gets a partial unique constraint on `(user, group)` where `brand_account IS NULL`, because the current constraint does not stop duplicate platform-wide rows in PostgreSQL.

### Family and consent (`models_family.py`)

- `Family(name, created_by)`; `FamilyMembership(family, user, relation=guardian, is_owner)`; `Family.parent_pin_hash` (the PIN that opens a child's space).
- `ChildProfile(family, first_name, date_of_birth, mode, system_username, avatar_seed, linked_user)`. `mode` is derived: age 5 to 7 `little`, 8 to 10 `junior`, 11 to 16 `standard` (Page 60). `system_username` is system-made (for example `TealComet09`); real names are never used publicly.
- `ConsentSettings` one-to-one with `ChildProfile`. Stored, editable flags with the defaults of Pages 29 to 32, 59: `approve_before_review=True`, `weekly_summary=True`, `show_on_kids_board=False`, `teacher_can_approve_schoolwork=False`, `teen_account_linking=False`, `mentor_direct_messages=False`, `moderated_teen_groups=False`, `public_profile=False`, `home_media_sharing=False`.
- **Locked protections** are not stored and cannot be edited: reviewers background-checked and safeguarding-trained, no open AI chat, no public profile under 13, no unmediated adult to child messages, badges and progress private to the parent, no public community under 13. They live in `LOCKED_PROTECTIONS` and the policy function enforces them; the consent API rejects any attempt to include them.

### Vetting, applications, invitations, conflicts (`models_trust.py`)

- `VettingCheck(subject, subject_kind, gate, status, cleared_at, reviewed_by, internal_notes)`, unique on `(subject, gate)`. Gates: `seniority_referee`, `background_check`, `character_certificate`, `police_verification`, `safeguarding_training`, `calibration`, `school_verification`. Status: `not_started in_progress needs_documents cleared failed`. Experts use the first six (Page 46 lists the referee as a column, so it is tracked alongside the five gates from Page 21); teachers use background, character, police and school verification. `internal_notes` are never serialised to the subject.
- `ProfessionalProfile(user, headline, years_in_field, niches, cleared_for_under_17)`. `cleared_for_under_17` is set only by a `vetting_admin`/`admin` action and only when background, character, police and safeguarding_training are all `cleared`; clearing is recorded with who and when.
- `ExpertApplication(user, requested_roles, status submitted/in_review/approved/declined, decided_by, decided_at)`; `TeacherApplication(user, school_name, status, ...)`. Approval grants the roles through `assign_role` and sets `User.status = active`.
- `OrganisationInterest(org_name, kind, contact_name, email, phone, message, status)`; no user is created (Page 10: accounts open soon after launch).
- `ConflictDeclaration(professional, subject_user or subject_child, reason family/friend/private_pupil/client/other, declared_by, locked)`.
- `Invitation(email, role, brand_account, invited_by, token_hash, expires_at, accepted_at)`; only the hash of the token is stored.

### Codes, preferences, data requests (`models_security.py`)

- `LoginCode(user, purpose login/reset, code_hash, expires_at, used_at, attempts)`.
- `NotificationPreference(user, role, topic, enabled)`, unique on `(user, role, topic)`; topics `progress reviews billing safety community`; `safety` cannot be disabled.
- `DataRequest(user, kind export/delete, status requested/processing/done/failed, requested_at, completed_at)`. Phase 2 stores and lists requests; the job that fulfils them is a later phase.

## Components and Interfaces

### Role context (RBAC fixes, approved high-risk files)

- `RBACService.assign_role(user, role, brand_account=None)`: creates or reactivates the row; writes the global group **only when `brand_account is None`**. `revoke_role` deactivates the row and removes the group only for platform-wide rows. `copy_permissions` stops adding scoped roles to groups.
- `RBACService.get_user_roles(user, brand_account)`: platform-wide rows plus rows for that organisation; with no organisation it returns **only** platform-wide rows (today it returns rows from every organisation).
- `has_org_permission` also counts platform-wide rows, so both functions agree.
- `RBACMiddleware`: `request.user_roles = held roles in force` computed with `get_user_roles` plus legacy group names, then narrowed to `{active_role}` when the claim is present and the user still holds it; a missing claim (old token) keeps all held roles. Cached for 5 minutes and invalidated by `assign_role`/`revoke_role`. An admin who switches to `parent` therefore has parent power only.
- Token claims (`DEPTokenObtainSerializer.get_token(user, active_role=None, remember=False)`): existing claims plus `active_role`, `roles` (held role names), `rem` (remember-me). Refresh keeps all of them. `brand_account_id` stays.

### Policy function (ABAC)

```python
decision = policy.check(actor, action, target=None, context=None)   # -> Decision(allowed, code, detail)
policy.require(actor, action, target)                                # raises PolicyDenied (403 flat body {detail, code})
policy.public_identity(subject)                                      # what anyone else may see
```

Evaluation order: account status, role capability (RBAC), then attribute rules. First denial wins; no rule can grant what RBAC denied.

| Reason code | Rule |
| --- | --- |
| `account_not_active`, `vetting_pending`, `account_paused`, `account_suspended` | Actor status |
| `missing_capability` | Active role lacks the capability |
| `conflict_own_family` | Actor is a guardian in the family of the work's owner, or is the owner |
| `conflict_declared` | A `ConflictDeclaration` exists between actor and subject |
| `not_cleared_for_minors` | Subject is under 17 and the actor's `cleared_for_under_17` is false |
| `under_13_closed` | Community, messaging or public profile involving an under-13 profile |
| `teen_messaging_locked` | 13 to 16 messaging without the parent's `mentor_direct_messages` consent |
| `teacher_link_required` | Teacher acting on a child without an approved link (the link model arrives in Phase 7; until then teachers are denied child data) |

`public_identity()` returns system username and avatar seed for anyone under 17, never the date of birth, and the name only for adults who allow it. Actions are a fixed enum (`review_work`, `view_child_profile`, `message_user`, `join_community`, `view_identity`, `manage_consents`); Phase 2 implements the rules above and their tests; later phases add actions, not rules.

### API (prefix `/api/v1`)

Public (`/auth/`):

| Method and path | Purpose | Notes |
| --- | --- | --- |
| `POST register/` | Doors 1 to 4: learner, parent, expert, teacher | Replaces the old payload (breaking, approved). Takes `role`, names, `email`, `password`, `date_of_birth`, `phone`, `preferred_language`, plus `expert_roles[]`, `headline`, `years_in_field` for experts and `school_name` for teachers. Learner under 13 is refused with `under_13_use_family_account`. Parent also creates a `Family`. Expert and teacher get `status=pending_vetting`, the application, and the vetting rows `not_started`. |
| `POST organisation-interest/` | Door 5 | Public, throttled, creates `OrganisationInterest` |
| `POST login/` | Password sign-in | Body `identifier` (or legacy `email`), `password`, `remember`. Lookup email, username, mobile. Wrong password: generic `invalid_credentials`. Status refusals are returned only **after** the password is verified. MFA roles get the existing challenge. |
| `POST login/code/request/` | One-time code | Always 202; cooldown 60 s, 5 per account per hour, 20 per IP per hour (existing `IDENTITY_RESEND_LIMITS`) |
| `POST login/code/verify/` | Verify code | Same outcome as a password sign-in; 5 attempts then the code dies |
| `POST password/forgot/`, `password/reset/` | Reset | 202 always; reset consumes a `LoginCode(purpose=reset)` and applies the password validators |
| `POST invitations/accept/` | Coordinator and staff invitations | Sets password, activates the `invited` user |
| `POST mfa/enroll/`, `mfa/verify/` | Existing | Enrol also accepts the `mfa_token`, so a user who must enrol can do it before holding an access token. When `TEACHER_MFA_BYPASS` is false, a user with no device gets `mfa_enrollment_required` instead of tokens (today any user without a device is let through). |
| `POST switch-role/` | Change workspace | Authenticated. Requires the role to be held and usable (`vetting_pending` and similar are refused with a code). Issues a new access and refresh pair with the new `active_role` and blacklists the old refresh token. |
| `POST refresh/`, `logout/` | Existing | Refresh keeps `active_role`, `roles`, `rem`; lifetime 30 days when `rem`, else 1 day |

Authenticated (`/identity/`):

| Method and path | Purpose |
| --- | --- |
| `GET me/` | Name, email, mobile (masked), `age_band`, language, status, `active_role`, `roles[]` each with `state` (`active`, `available`, `pending_vetting`, `addable`), family summary, professional summary. Never returns the date of birth of anyone but the caller. |
| `POST roles/add/` | Add parent, learner, teacher or expert to the existing account. Cannot add coordinator, staff, admin or organisation roles. |
| `GET, PATCH preferences/` | Language and notification preferences |
| `POST data-requests/` | Export or delete request (one open request per kind) |
| `POST invitations/` | `admin`, or an organisation user with `invite_coordinators` for their own organisation |

Errors on these endpoints use the existing flat shape `{detail, code}` (via `FlatAPIException`). Every code is in the frontend catalogue.

### Auth flow rules

- Statuses: `suspended`, `paused`, `pending_vetting` cannot sign in to a professional workspace; a pending expert or teacher can still sign in as a learner or parent if they hold that role, and sees the pending state in Settings. `invited` can only accept the invitation.
- Age: a self-registered learner needs a date of birth and must be 13 or over; 13 to 16 accounts start private, with messaging locked until a parent links them.
- `temporary_password_expires_at` and `must_change_password` are written today but never read. They stay for the brand and organisation flows and are now enforced at sign-in (`temporary_password_expired`).
- **Seed and production:** the new code treats the environment as production when `settings.ENVIRONMENT == "production"` **or** `DJANGO_ENV == "production"` (the old migrations read one variable, the settings the other). A new system check fails startup in production if the `admin` user still has the default password `DEPAdmin123!`.

### Frontend

**Layout.** `[locale]/layout.tsx` keeps html, fonts, theme script and the provider. New `(public)/layout.tsx` adds skip link, `SiteHeader`, `main`, `SiteFooter`, with its own `not-found.tsx` and `error.tsx` so the 404 keeps the shell. New `(focused)/layout.tsx` adds a `FocusedHeader` ("Already a member? Sign in" and "Back to home") for Page 6 and the join forms. The `(legacy)` group, `legacy.css` and the five old pages are deleted; their two test files are removed with them. `/` becomes a short interim home in `(public)` (Join DEP, Sign in) until Phase 3.

**Routes.** `/join` (Page 6), `/join/learner`, `/join/parent`, `/join/expert`, `/join/teacher`, `/join/organisation`, `/sign-in` (Page 13), `/forgot-password`, `/reset-password`, `/accept-invitation`, `/settings` (Page 15: status, role switch, language and theme), `/settings/notifications`, `/settings/account`. `ROUTES.join` becomes `/join`; footer "As a learner" points to `/join/learner`; `homeFor(role)` returns `/settings` for every role until later phases add dashboards.

**Session.** `lib/auth.ts` keeps the token in memory (never `localStorage`) and now reads `active_role` and `roles`; `Role` becomes the full catalog union. A client `SessionProvider` loads `/identity/me/`, exposes `useSession()` and `switchRole()`, and a `RequireSession` wrapper redirects to `/sign-in` for `/settings*`. `ApiError` gains `code` (from `code` or `errors[0].code`) so screens can show a translated, kind message. `api.ts` also gains `get`, `patch`.

**New primitives** (only tokens, only what these pages need): `Field` (label, hint, error with `aria-describedby`), `TextField`, `SelectField`, `Checkbox`, `Switch` (a styled checkbox with `role="switch"`), `Notice` (info, success, critical, always with words and an icon), `RoleCard`, `SubNav` (links with `aria-current`). Buttons are the existing `Button`.

**Pages.** Content is exactly the screen spec's, in the coaching voice, in `Join`, `SignIn`, `Settings`, `Roles`, `AuthErrors` and `Forms` namespaces for en, ur, fr, de (drafts for review). Page 6: five `RoleCard`s, eyebrow, title, subtitle, footer note. Page 13: greeting, identifier and password, keep-me-signed-in, forgotten password link, `Sign in` and `Send me a one-time code instead`, then the code step and the MFA step inline, the age notice (13 to 16, under 13, parents) and the safety reminder with a Report a concern link. Page 15: SubNav (Settings, Role switch, Notifications, Account and privacy), "Signed in as", one card per role (Active, Switch to, Add this role) and the safeguarding separation text; the notifications and account pages hold the preferences and the export and delete requests. The theme choice (system, light, dark) sets the `dep-theme` cookie the Phase 1 script already reads.

## Seed data

`make seed-data` runs the existing three migration-based seeds and the new `seed_people`, in one transaction each, idempotent (`update_or_create` on username). Sample users use `@dep.local` emails and the password from `SEED_USER_PASSWORD` (default `DEPTest123!`); passwords are set only on creation. `--reset` removes only `@dep.local` sample data.

| Group | Users (username is the lowercase first name plus initial) |
| --- | --- |
| Learners | Bilal A. (adult, Lahore), Iqra N., Hina K., Sana R., BlueComet27 (14, Zara, linked), SwiftRiver58 (13 to 16, parent P-2041), BraveFalcon04 (13 to 16) |
| Parents and families | Ayesha Khan (parent, verifier, mentor; family FA-1032 with Ali, 8, Junior, and Zara linked to BlueComet27; consents as Page 59); Parent P-2041 (family with SwiftRiver58) |
| Teachers | Ms Sana (active, 4 checks cleared), Ms Amina (pending, school verification waiting), Ms Farah (active), Mr Kamran (pending, background check running) |
| Experts | Imran A. (all cleared, cleared for under-17s), Nadia Q. (all cleared, cleared for under-17s), Faisal M. (active, adults only, safeguarding training not started), Omar H. (active, adults only, police verification in progress), Rabia T. (paused, cleared, with a declared conflict for SwiftRiver58's family), Hassan R. (pending, nothing started) |
| Coordinators | Mahnoor S. (active), Zainab F. (invited, with a live invitation) |
| Staff | One user per staff group, including the safeguarding lead; plus `admin` with a platform-wide admin role |
| Organisations | Sample Employer (employer), Company Ltd (sponsor), Sample School (school) as `BrandAccount`s with an org user each, plus one pending `OrganisationInterest` |

Decisions to record: the screen spec contradicts itself on experts (Page 46 shows Imran, Nadia, Rabia, Faisal and Omar as unfinished applicants; Pages 36, 41, 45 and 49 show them working, cleared or paused). The seed follows the operational pages (36, 41, 45, 49) and uses Page 46's gate states for Hassan R.; Phase 9 can add queue-only applicants when it builds that screen. Teacher access to children, class rosters and reviews are not modelled until Phases 6 to 8, so they are seeded then.

Production: only groups are synced; the admin is created or updated only when `SEED_SUPERUSER_PASSWORD` is set, and the command exits non-zero if the admin still has the default password and no new one is given. `docs/seed-data.md` (rewritten with the user table), `.env.example` (`SEED_*`, `DJANGO_ENV`) and the test fixtures are updated together. The older `.kiro/specs/dev` spec is marked superseded.

## Error Handling

- Sign-in failures use stable codes: `invalid_credentials`, `account_suspended`, `account_paused`, `vetting_pending`, `invited_accept_first`, `temporary_password_expired`, `mfa_enrollment_required`, `code_invalid`, `code_expired`, `too_many_attempts` (with `Retry-After`), `under_13_use_family_account`. No code is returned before the password or code has been verified, so an email's existence is never revealed.
- Policy denials raise `PolicyDenied` (403, flat body, `code` from the table above).
- Registration is atomic: user, family or application and vetting rows commit together; the email is sent in `on_commit`, through Celery when `IDENTITY_EMAIL_ASYNC` is on, with failures logged and never shown to the user.
- The frontend maps each code to a catalogue message in the coaching voice ("That code didn't work. Let's send you a fresh one."), shown in a `Notice` next to the field or form, never as raw server text.

## Testing Strategy

You approved tests for the safety rules. Backend, in Docker with the verified command:

- **Real-token tests** (not `force_authenticate`): role context with `active_role`; switching role; an admin who switches to parent loses admin power; scoped role does not appear in global groups; revoke in one organisation keeps the role in another.
- **Policy tests**: one test per reason code, including conflict by family, declared conflict, uncleared reviewer on under-17 work, under-13 closed, teen messaging locked, and `public_identity` never returning a date of birth or real name for a minor.
- **Auth tests**: sign-in by email, username and mobile; each status refusal; generic failure; code request always 202; code limits and expiry; reset flow; MFA enrolment path; remember-me lifetimes; claims survive refresh.
- **Registration tests** for every door, including the under-13 refusal and the family creation.
- **Seed tests**: run twice, same counts; every scenario in the table exists; production creates no sample users; the default-password guard.
- `makemigrations --check` clean; the baseline comparison (no passing test regresses); the 3 rewritten register tests and the 4 RBAC integration failures classified.
- A data backup (`pg_dump`) before running migrations against the running dev database, and seeding there only after your go-ahead in the tasks.

Frontend: `tsc --noEmit`, the existing catalogue test (extended automatically by the new namespaces), `next build`, then headless-Chrome checks like Phase 1 (Pages 6, 13, 15 in all four languages, light and dark, 360px and desktop, Urdu RTL) and an end-to-end run against the Docker backend through the Next `/api` proxy: register, sign in, switch role, change preferences.

## Correctness Properties

1. **Role isolation.** For any user and any two organisations, granting or revoking a scoped role in one never changes the roles in force in the other or in the global groups.
2. **Active-role bound.** For any request, the permissions in force are a subset of those of the token's `active_role`; a stale or forged `active_role` the user does not hold never widens access.
3. **Minor privacy.** For any serialisation reachable by another user, an under-17's date of birth and real name never appear.
4. **Conflict closure.** For any actor who is a guardian of, equal to, or has a declared conflict with a work's owner, `policy.check(review_work)` denies, whatever roles the actor holds.
5. **Clearance monotonicity.** `cleared_for_under_17` can be true only while the required gates are all `cleared`; changing a required gate away from `cleared` clears the flag.
6. **No oracle.** For any identifier, the response to `login/` before credentials are verified, to `login/code/request/` and to `password/forgot/` is identical whether or not the account exists.
7. **Seed idempotence.** Running `seed_data` n times leaves the same rows as running it once, and never changes an existing password.

## Risks and notes

- High-risk files edited (approved): `apps/rbac/services.py`, `apps/rbac/middleware.py`, `apps/identity/models.py`. Each is covered by tests written first and by the baseline comparison.
- Applying migrations and seeding the running dev database changes your data; a backup comes first.
- Existing users have no date of birth. Treating them as adults is a stopgap; a prompt to add it belongs with Settings in Phase 4.
- Email addresses are not verified at sign-up in this phase (a one-time-code email check is a small follow-up). It cannot take over an existing account, because emails are unique.
- Expert and coordinator MFA matches today's teacher behaviour, with the bypass made explicit by `TEACHER_MFA_BYPASS` and the enrolment path added.
- Translations for the new screens are drafts and need native review, as in Phase 1.
- Legacy sign-in, sign-up, organisation sign-up and dashboard pages and their two test files are deleted; `organization/register/` stays on the backend, unused by the new screens.
- Dead code found, not touched: `OnboardingGateMiddleware` gates `user.role == "brand"`, a value that no longer exists.

## As built

Differences from the design above, in the order they came up.

- **One email task.** `send_identity_email(kind, to_email, language, ctx)` in `apps/identity/tasks.py` replaces the planned `send_login_code_email`. It sends the login code, password reset, invitation and related emails in en, ur, fr and de, and is queued on commit.
- **Role grants (`_check_grant` in `apps/rbac/services.py`).** Staff, organisation and admin roles need a platform admin. The legacy organisation `admin` role may also be granted by an admin of the same brand, and by the brand owner at organisation sign-up. `coordinator` may also be granted by an organisation user holding `invite_coordinators`. This was added after the existing property tests showed organisation sign-up breaking without it.
- **Group meaning.** A Django group means "holds this role platform-wide". Scoped roles live only in `UserOrganizationRole` rows with a brand account.
- **Token lifetime.** `remember` defaults to `None`, which keeps the old 7-day refresh lifetime. `True` gives 30 days, `False` gives 1 day. The `rem` claim is only written when `remember` was given. After TOTP the token carries `mfa: true`.
- **Middleware cache skipped.** `apps/rbac/middleware.py` narrows `request.user_roles` to `{active_role}` when that role is held, and to nothing otherwise. The 5-minute role cache from task 3.3 was not built.
- **MFA.** The MFA token payload is `"<user_id>|<remember flag>"`. `MFAEnrollAPIView` is `AllowAny` and accepts either a JWT or an `mfa_token`. With `TEACHER_MFA_BYPASS` false, a user with no TOTP device gets 403 `mfa_enrollment_required`. The enrolment screen shows the setup key and backup codes; the QR image is not drawn.
- **Statuses.** Pending expert and teacher registrants get `status=pending_vetting` and no role rows. Sign-in is refused with `vetting_pending` only when the user holds no usable role. Paused, suspended and invited accounts are refused only after the password or code is verified.
- **Invited accounts.** An invited user has an unusable password, so a password sign-in returns `invalid_credentials`. `invited_accept_first` is reachable only for an invited user who has a usable password; the seed gives Zainab Farooq one so the message can be demonstrated.
- **Children's usernames.** Under-17 self-registered learners get a system-made username (`make_system_username`). `User.save` lowercases usernames, so the seeded teens are `bluecomet27`, `swiftriver58` and `bravefalcon04`.
- **Register contract.** `POST /api/v1/auth/register/` now takes the four-door payload. The three old `test_auth_register.py` tests were rewritten for it, and `test_pbt_register_assigns_dep.py` was updated.
- **System check.** `identity.E001` (default admin password) uses `Tags.database`, so it runs on `migrate` and `check --database`, not on every start-up.
- **Seeds.** `seed_data` runs a `people` seed last. In production it refuses `--reset` and raises `CommandError` while the admin still has `DEPAdmin123!`. Run `make seed-data` in each other environment.
- **Settings split.** Settings is four routes: `/settings` (appearance and language), `/settings/roles`, `/settings/notifications`, `/settings/account`. `ROUTES.settingsRoles` was added.
- **Layout groups.** The root locale layout holds only the providers. `(public)` has the header and footer; `(focused)` has `FocusedHeader` and holds join and auth pages. `NavMenu` was not changed.
- **Right-to-left fields.** Email, telephone, password and `identifier` inputs are always `direction: ltr` (`forms.css`). The Urdu identifier placeholder uses a slash instead of "یا" so it no longer reorders.
- **Tasks skipped by instruction.** 1.1 (whole-suite baseline) and 8.2 (whole-suite run).
- **Test results.** `apps/identity/tests` and `apps/rbac/tests` show only baseline failures: three in `test_auth_refresh.py`, four in `test_rbac_api_integration.py` (`test_escalation_blocked`, `test_assign_role`, `test_revoke_role`, `test_brand_admin_can_access`), one in `test_integration_grant_flow.py`, and rbac property tests 3, 4, 5, 6 and 8. Seed tests pass. `makemigrations --check` is clean.
- **Rate limit seen in the browser run.** nginx limits `/api/*/auth/*` to 10 requests a minute per address (burst 5). A fast scripted run gets a 503, which the sign-in form shows as the generic message. Nginx was not changed (out of scope). Worth reviewing before many learners share one school network.
- **Native review needed.** Urdu: "آتھنٹیکیٹر", "سیٹ اپ کی", "آجر", "بچوں کے تحفظ کا سربراہ", and Light and Dark are transliterated. French: "Faire part de mon intérêt" and "Demande votre attention" read awkwardly; "E-mail" has no precedent in the catalogue. German: role nouns are gender-neutral and need a check.
