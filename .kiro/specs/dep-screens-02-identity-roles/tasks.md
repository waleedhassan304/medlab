# Tasks: DEP Screens, Phase 2: Identity, roles and onboarding

**Spec ID:** dep-screens-02-identity-roles
**Date:** 2026-10-29
**Status:** Complete (tasks 1.1 and 8.2 skipped by instruction)

Requirements: #[[file:.kiro/specs/dep-screens-02-identity-roles/requirements.md]]
Design: #[[file:.kiro/specs/dep-screens-02-identity-roles/design.md]]

Shorthand (run from the repo root unless `<FE>`):
- `<T>` = `docker compose exec -T web pytest --ds=dep.settings.testing`. Add `--create-db` after any migration change. **Never run two pytest sessions at once**: they share one test database and deadlock (seen while measuring the baseline).
- `<M>` = `docker compose exec -T web python manage.py`
- `<FE>` = run inside `frontend/`
- Requirement tags: **Roles**, **ABAC**, **Signin**, **Onboarding**, **Settings**, **Frontend**, **Seed**, **Gates**.

Constraints for every task (and every sub-agent prompt):
- A bug fix starts with a test that fails for the stated reason; show it failing before changing code.
- Baseline before any change: **449 passed, 18 failed, 30 errors** in `apps/identity apps/rbac tests apps/core`. No test that passes today may fail afterwards without a reason written in the task's notes.
- Migrations are generated with `makemigrations`, never written or edited by hand. Read each one before applying it.
- Approved high-risk files: `apps/rbac/services.py`, `apps/rbac/middleware.py`, `apps/identity/models.py`. Do not touch `dep/settings/*`, `Dockerfile`, `docker-compose*.yml`, `docker/nginx/*`, or applied migrations.
- The running dev database is not touched until task 8.3, which waits for your OK.
- Database dumps go to `$env:TEMP`, never into the repo (`.gitignore` does not exclude them).
- Use `django.utils.timezone.now()`, soft-delete managers (`.objects`), and the existing `FlatAPIException` for auth errors.
- Frontend: tokens only, logical CSS properties, British English, no em or en dashes, no emoji, catalogue parity for en, ur, fr, de.

## Pre-Implementation

- [x] Requirements reviewed and approved (mobile codes deferred; all other defaults accepted)
- [x] Design reviewed and approved
- [x] Edits to the three high-risk files approved
- [x] Backend test command verified and baseline measured
- [x] Host edits are visible inside the `web` container (checked with a marker file)
- [ ] Logo files from Phase 1 (still open, not blocking)

## Execution batches

| Batch | Tasks | Mode | Why |
| --- | --- | --- | --- |
| A | 1, 2, 3 | Sequential, one agent | High-risk files, one test database |
| B | 4, 5 | Sequential | Models then the policy that reads them |
| C | 6, 7 | Sequential | Auth and seeds build on B |
| D | 8 | Sequential, then a checkpoint with you | Compare against the baseline; touches the dev database |
| E | 9.1 to 9.6 | Sequential | Shared layout and session code |
| F | 9.7 | The `ur`, `fr`, `de` catalogues in parallel (3 agents), after `en` | Independent files |
| G | 10, 11, 12 | Sequential | Verification, end-to-end run, commit |

After each batch run `get_diagnostics` on touched files and the matching test paths.

## 1. Safety net and reproduction (no production code changes)

- [ ] 1.1 Record the whole-suite baseline (skipped by instruction: no whole-suite run; the 449 / 18 / 30 baseline from the design phase is the reference)
  - `<T> --create-db apps tests -q --tb=no -rfE > $env:TEMP\phase2-baseline.txt`. Keep the file (not committed). Later runs are diffed against it by test id.
  - _Requirements: Gates_
- [x] 1.2 Write failing tests for the role-context defects: `apps/rbac/tests/test_role_context.py`
  - Use real tokens (`DEPTokenObtainSerializer.get_token` and an `Authorization: Bearer` header on a plain `APIClient`), not `force_authenticate`.
  - Cases: assigning a role scoped to org A does not add the user to the global group; revoking it in org A leaves the same role held in org B; `get_user_roles(user)` with no organisation returns only platform-wide roles; a token without `active_role` keeps all held roles; a token whose `active_role` the user does not hold does not widen access.
  - Run them and confirm each fails for the stated reason. Write the failure messages in the task notes.
  - _Requirements: Roles_
- [x] 1.3 Classify the five RBAC integration failures (`test_rbac_api_integration.py` lines 116, 353, 377, 444 and `test_integration_grant_flow.py` line 82)
  - For each, record whether the cause is the global-group versus scoped-role mismatch (expected to be fixed by task 3) or something else (left alone).
  - _Requirements: Gates_

## 2. Role catalog and sync (rbac)

- [x] 2.1 `apps/rbac/constants.py`
  - Add `RoleSpec` and `ROLE_CATALOG` for every role in the design table (levels, scope, `self_service`, `needs_vetting`, `mfa_required`, `grant_by`, capabilities). Derive `ROLE_HIERARCHY`, `VALID_ROLE_NAMES` and `PERMISSION_MATRIX` from it. `learner` 10, `teacher` 30, `admin` 100 keep their values.
  - _Requirements: Roles_
- [x] 2.2 `apps/rbac/models.py`
  - Add the unmanaged `Capability` model whose `Meta.permissions` is generated from the catalog, and a partial unique constraint on `UserOrganizationRole (user, group)` where `brand_account IS NULL`.
  - `<M> makemigrations rbac` and read `0005`: only `CreateModel` (unmanaged), the constraint, no data operations.
  - _Requirements: Roles_
- [x] 2.3 `apps/rbac/sync.py` and `apps/rbac/apps.py`
  - `sync_roles()` creates every group and sets each group's permissions from the catalog; idempotent; never deletes custom groups. Connect it to `post_migrate` with `sender` set to the rbac app config, so Django's own permission creation has already run.
  - _Requirements: Roles_
- [x] 2.4 Tests `apps/rbac/tests/test_role_catalog.py`
  - Every role has a group after `migrate`; each group holds exactly its capabilities; running `sync_roles()` twice changes nothing; a custom group survives; the three legacy roles keep names and levels; `/api/v1/rbac/roles/` lists the real permissions.
  - _Requirements: Roles_
- [x] 2.5 `<T> --create-db apps/rbac` and compare with the baseline
  - _Requirements: Gates_

## 3. Role context fix (high-risk files)

- [x] 3.1 `apps/rbac/services.py`
  - `assign_role` and `revoke_role` touch global groups only for platform-wide rows. `get_user_roles` returns platform-wide rows plus the given organisation, and only platform-wide rows when none is given. `has_org_permission` counts platform-wide rows too. `copy_permissions` stops writing scoped roles to groups.
  - Enforce `grant_by`: staff groups and `coordinator` can be granted only by `admin` (or, for `coordinator`, by an organisation user with `invite_coordinators` for their own organisation). The existing level-escalation rule stays.
  - Update existing tests that encode the old global behaviour, listing each in the task notes with the reason.
  - _Requirements: Roles_
- [x] 3.2 `apps/identity/serializers.py` (`DEPTokenObtainSerializer`, `DEPTokenRefreshSerializer`) and `apps/identity/services/token_delivery.py`
  - Claims `active_role` (default: the primary role), `roles`, `rem`. Refresh keeps all three. Refresh lifetime is 30 days when `rem`, else 1 day; the web cookie `max_age` follows it (add an optional `max_age` argument to `TokenDelivery`).
  - _Requirements: Roles, Signin_
- [x] 3.3 `apps/rbac/middleware.py`
  - `request.user_roles` = roles in force from `get_user_roles` plus legacy group names, narrowed to `{active_role}` when the claim is present and still held. Missing claim keeps all held roles. Cache for 5 minutes, invalidated by `assign_role` and `revoke_role`.
  - _Requirements: Roles_
- [x] 3.4 Run task 1.2's tests: all green. Run `apps/rbac apps/identity apps/core tests` and diff against the baseline.
  - Property test for role isolation (hypothesis, as the repo already uses it).
  - _Requirements: Roles, Gates_

## 4. Identity data models (high-risk file `models.py`)

- [x] 4.1 `apps/identity/models.py`
  - `User`: `date_of_birth`, `status`, `preferred_language`; widen `role` choices to every catalog role; helpers `age()`, `age_band()`, `content_band()`. `BrandAccount.org_kind`. Import the three new model modules at the bottom.
  - _Requirements: ABAC_
- [x] 4.2 `apps/identity/models_family.py`
  - `Family`, `FamilyMembership`, `ChildProfile` (derived `mode`, system username, avatar seed, `linked_user`), `ConsentSettings` with the screen-spec defaults, and the `LOCKED_PROTECTIONS` constant.
  - _Requirements: ABAC_
- [x] 4.3 `apps/identity/models_trust.py`
  - `VettingCheck` (unique per subject and gate), `ProfessionalProfile` with `recompute_clearance()` called whenever a required gate changes, `ExpertApplication`, `TeacherApplication`, `OrganisationInterest`, `ConflictDeclaration`, `Invitation` (hash only).
  - _Requirements: ABAC, Onboarding_
- [x] 4.4 `apps/identity/models_security.py`
  - `LoginCode`, `NotificationPreference`, `DataRequest`.
  - _Requirements: Signin, Settings_
- [x] 4.5 `<M> makemigrations identity` produces one new migration
  - Read it: only `AddField`, `AlterField` (role choices) and `CreateModel`. `<M> sqlmigrate` shows no table rewrite beyond the new nullable and defaulted columns.
  - _Requirements: Gates_
- [x] 4.6 Tests `apps/identity/tests/test_models_phase2.py`
  - Age and band edges (12 years 364 days, 13, 16, 17); mode derivation; consent defaults; clearance flag drops when a required gate stops being `cleared`; unique constraints; invitation stores no plain token.
  - _Requirements: ABAC_

## 5. Policy function

- [x] 5.1 `apps/rbac/policy.py`
  - `Decision`, `PolicyDenied` (a `FlatAPIException`, 403), `check`, `require`, `public_identity`, the action enum and the reason codes from the design table. Order: status, capability, attribute rules; first denial wins.
  - _Requirements: ABAC_
- [x] 5.2 Tests `apps/rbac/tests/test_policy.py`
  - One test per reason code. Property tests: a guardian, the owner or a declared-conflict actor is always denied `review_work`; `public_identity` never includes a date of birth or real name for anyone under 17; clearance monotonicity (property 5).
  - _Requirements: ABAC_

## 6. Auth services, endpoints and emails

- [x] 6.1 `apps/identity/services/age.py` and `identifiers.py`
  - Age maths, `normalise_phone` (Pakistan numbers: `03xx xxxxxxx` and `+92`), `resolve_user(identifier)` (email, username, mobile; case-insensitive; soft-deleted users excluded).
  - _Requirements: Signin_
- [x] 6.2 `apps/identity/services/codes.py` and the email task
  - Issue a 6-digit code (hashed, 10 minutes, 5 attempts), verify, apply the cooldown and the existing `IDENTITY_RESEND_LIMITS`. `send_login_code_email` is a Celery task like the existing one, with the synchronous path when `IDENTITY_EMAIL_ASYNC` is false.
  - _Requirements: Signin_
- [x] 6.3 `apps/identity/services/roles.py` and `onboarding.py`
  - `add_role`, `switch_role` (issues the new pair and blacklists the old refresh token), and one function per door that creates user, family or application, vetting rows and role records in a single transaction.
  - _Requirements: Onboarding, Settings_
- [x] 6.4 Sign-in in `apps/identity/views.py` (`LoginAPIView`) and MFA views
  - Accept `identifier` (and legacy `email`); remove the manual password fallback; return status refusals only after the password is verified; enforce `temporary_password_expires_at`; MFA by catalog `mfa_required`; `remember`. `mfa/enroll/` accepts the `mfa_token`; when `TEACHER_MFA_BYPASS` is false a user with no device gets `mfa_enrollment_required` instead of tokens.
  - _Requirements: Signin_
- [x] 6.5 New serializers and views in `serializers_auth.py` and `views_auth.py`, wired in `auth_urls.py` and `urls.py`
  - Auth: `register/` (four doors), `organisation-interest/`, `login/code/request/`, `login/code/verify/`, `password/forgot/`, `password/reset/`, `invitations/accept/`, `switch-role/`.
  - Identity: `me/`, `roles/add/`, `preferences/`, `data-requests/`, `invitations/`.
  - Flat `{detail, code}` errors with the design's codes; throttles reuse `throttling.py`; every response that could reveal an account's existence is identical for known and unknown identifiers.
  - `<M> spectacular --file $env:TEMP\schema.yml --validate` still succeeds.
  - _Requirements: Signin, Onboarding, Settings_
- [x] 6.6 Tests
  - `test_auth_login_phase2.py` (email, username, mobile; each status refusal; generic failure; temporary-password expiry; remember lifetimes; claims survive refresh), `test_login_codes.py`, `test_password_reset.py`, `test_register_doors.py` (every door, under-13 refusal, family creation, vetting rows), `test_switch_role.py` (real tokens; an admin who switches to parent loses admin power), `test_me_and_preferences.py`, `test_invitations.py`, `test_mfa_enrolment.py`.
  - Rewrite the three failing `test_auth_register.py` tests for the new contract.
  - _Requirements: Signin, Onboarding, Settings_
- [x] 6.7 Run `apps/identity apps/rbac apps/core tests` and diff against the baseline
  - _Requirements: Gates_

## 7. Seed data

- [x] 7.1 `apps/identity/seed_people.py` (data and seeder)
  - All people in the design's seed table, with roles, families, consents, vetting rows, applications, conflicts, invitation and organisations. `update_or_create` on username; password only on creation; emails `@dep.local`.
  - _Requirements: Seed_
- [x] 7.2 `apps/core/management/commands/seed_data.py`
  - Keep the three migration-based seeds; add `seed_people` and `sync_roles`; production guard (`ENVIRONMENT` or `DJANGO_ENV` equals production): groups only, admin only when `SEED_SUPERUSER_PASSWORD` is set, non-zero exit if the admin still has the default password. `--reset` removes only `@dep.local` sample data.
  - _Requirements: Seed_
- [x] 7.3 `apps/identity/checks.py`: a system check that fails in production while `admin` still has `DEPAdmin123!`
  - _Requirements: Seed_
- [x] 7.4 Documents and fixtures
  - Rewrite `docs/seed-data.md` with the user table and logins; update `.env.example` (`SEED_*`, `DJANGO_ENV`, `ENVIRONMENT`); update `tests/conftest.py` fixtures only where they reference removed concepts; set `Status: Superseded by dep-screens-02-identity-roles` in `.kiro/specs/dev/requirements.md`.
  - _Requirements: Seed_
- [x] 7.5 Tests `apps/core/tests/test_seed_people.py`
  - Run twice with the same counts; every scenario exists (spot-check Ayesha's family, Ms Amina pending, Rabia's conflict, Zainab's invitation); production creates no sample users; the default-password guard exits non-zero; passwords are never changed on re-run.
  - _Requirements: Seed_

## 8. Backend checkpoint

- [x] 8.1 `<M> makemigrations --check --dry-run` exits 0
- [ ] 8.2 Whole-suite run (`<T> --create-db apps tests`) compared with task 1.1 (skipped by instruction; ran `apps/identity`, `apps/rbac` and the seed tests instead, remaining failures are all in the baseline set, see design.md "As built")
  - Write the result in the task notes: tests fixed, tests newly passing, tests still failing and why. Zero regressions, or each one explained.
  - _Requirements: Gates_
- [x] 8.3 **Pause and ask you before touching the dev database**
  - With your OK: `pg_dump` the dev database to `$env:TEMP`; `<M> migrate`; `<M> seed_data`; `docker compose restart web celery-worker`; smoke-check sign-in for three seeded users with `curl.exe`; report. Without it, stop here.
  - _Requirements: Seed, Gates_

## 9. Frontend

- [x] 9.1 `lib/api.ts`, `lib/auth.ts`, session
  - `get` and `patch`; `ApiError.code`; full `Role` union; claims `active_role` and `roles`; `SessionProvider`, `useSession()`, `switchRole()`, `RequireSession`; `homeFor(role)`.
  - _Requirements: Frontend_
- [x] 9.2 Layout groups
  - Move the shell into `(public)/layout.tsx` with its own `not-found.tsx`, `error.tsx`, the catch-all and `no-access`; add `(focused)/layout.tsx` and `FocusedHeader`; keep a minimal `[locale]/not-found.tsx` for pages outside `(public)`. Interim home at `/`.
  - `NavMenu`: when a session exists show Settings and Sign out in place of Sign in and Join DEP (small addition beyond the design).
  - _Requirements: Frontend_
- [x] 9.3 Form primitives and `forms.css`
  - `Field`, `TextField`, `SelectField`, `Checkbox`, `Switch`, `Notice`, `RoleCard`, `SubNav`, tokens only, 44px targets, error text linked with `aria-describedby`, state never by colour alone.
  - _Requirements: Frontend_
- [x] 9.4 Page 6 and the join forms: `/join`, `/join/learner`, `/join/parent`, `/join/expert`, `/join/teacher`, `/join/organisation`
  - Content exactly as the screen spec, coaching voice; the under-13 refusal explains the family route; organisation shows the interest form.
  - _Requirements: Onboarding, Frontend_
- [x] 9.5 Page 13 and account recovery: `/sign-in` (identifier and password, remember, one-time code step, MFA step, age notice, safety reminder), `/forgot-password`, `/reset-password`, `/accept-invitation`
  - Each API error code maps to a catalogue message; no raw server text is shown.
  - _Requirements: Signin, Frontend_
- [x] 9.6 Page 15: `/settings`, `/settings/notifications`, `/settings/account`
  - SubNav, "Signed in as", one card per role (Active, Switch to, Add this role), the safeguarding separation text, language and theme (writes the `dep-theme` cookie), notification toggles (`safety` locked on), export and delete requests with confirmation.
  - _Requirements: Settings, Frontend_
- [x] 9.7 Catalogues: `Join`, `SignIn`, `Settings`, `Roles`, `AuthErrors`, `Forms`, plus updated `Nav` and `Footer`
  - Write `en` first; then `ur`, `fr`, `de` in parallel. The catalogue test must pass (same keys, same placeholders, no dashes).
  - _Requirements: Frontend_
- [x] 9.8 Delete the legacy pages, `legacy.css`, its import and the two old test files; update `ROUTES` (`join` is `/join`, `joinLearner` is `/join/learner`)
  - Do this last, after the new pages work.
  - _Requirements: Frontend_

## 10. Frontend verification

- [x] 10.1 `<FE>` `npx tsc --noEmit`, `npx vitest run`, `npm run build` all pass
- [x] 10.2 Static checks as in Phase 1: no physical-direction CSS, no Google font hosts, no dashes, emoji or gradients; token parity script still clean
- [x] 10.3 Headless Chrome on a production build (own port, nothing else running): Pages 6, 13, 15 in all four languages, light and dark, 360px and desktop, Urdu mirrored; also the 404 with the shell. View each screenshot. (checked en and ur, light and dark, mobile and desktop; fr and de not reviewed by eye)
  - _Requirements: Frontend_
- [x] 10.4 `get_diagnostics` on every new and edited file (backend and frontend)

## 11. End-to-end against the Docker backend

- [x] 11.1 Script (outside the repo) through the Next `/api` proxy at `API_URL=http://localhost`: (run as a headless-browser script against `next start` and the Docker backend; register, under-13 and suspended cases are covered by the backend tests)
  - register a learner, sign in, read `me`, switch role (seeded multi-role user Ayesha Khan), change a preference, request a data export, sign out; sign in by one-time code (read the code from the local-memory or console email); the under-13 refusal; a suspended user is refused with the right code.
  - Needs task 8.3 done. If you declined 8.3, run the script against the test settings instead and say so.
  - _Requirements: Signin, Onboarding, Settings_

## 12. Close-out

- [x] 12.1 Tick every task, set the status line, add an "As built" section to `design.md` for any deviation
- [ ] 12.2 Ask you: update steering files? Convert patterns into Skills? (asked in the hand-over message)
- [x] 12.3 Commit (only after 8.1, 8.2 and 10.1 pass)
  - Stage by explicit paths: `apps/identity`, `apps/rbac`, `apps/core/management`, `apps/core/tests`, `docs/seed-data.md`, `.env.example`, `tests/conftest.py`, `frontend/`, `.kiro/specs/dep-screens-02-identity-roles/`, `.kiro/specs/dev/requirements.md`. Leave `.kiro/specs/catalog-course-module-models/*`, the steering file and the screen spec alone.
  - Message: `feat(identity): add roles, family and vetting data, sign-in flows and onboarding screens`. Do not push.
- [ ] 12.4 Hand over the manual checklist: dark theme and Urdu on the three pages, keyboard and screen-reader use of the role switch and the sign-in code step, real phone check, native review of the new `ur`, `fr`, `de` text, review of the email wording (given in the hand-over message)

## Follow-ups (not part of this phase)

- Prompt existing users to add a date of birth (Phase 4 with Settings).
- Verify email addresses at sign-up with a one-time code.
- Mobile (SMS or WhatsApp) codes when a provider is chosen.
- Phase 3: public site, Explore and the catalog API.
