# Requirements: DEP Screens, Phase 2: Identity, roles and onboarding

**Spec ID:** dep-screens-02-identity-roles (branch `dev`, no ticket ID)
**Date:** 2026-10-29
**Status:** Draft

## Summary

Phase 2 of building every screen in #[[file:docs/dep_screen_specifications.md]]. It gives DEP the roles and rules that every later screen depends on, then builds the three screens that sit on top of them: **Page 6** (choose your door), **Page 13** (sign-in) and **Page 15** (settings and role switching).

Today the platform has three roles (`learner`, `teacher`, `admin`), one role per user, no age, family, consent or vetting data, and no way to switch roles. The screen spec needs parents, children, teens, experts (five kinds), coordinators, organisation users and admin staff, a user who holds several of these at once, and rules such as "an expert can never review their own child's work". This phase adds the data model, the attribute-based rules (ABAC) on top of the existing role-based checks (RBAC), the auth flows the screens need, and seed data for every role.

## Affected Services

- `apps/identity` (users, registration, login, new family, consent, vetting and application models).
- `apps/rbac` (new groups, permission matrix, role-scoping fixes, attribute rules). **High-risk files** per the team autonomy policy: `apps/rbac/services.py`, `apps/rbac/middleware.py`, `apps/identity/models.py`. They need your explicit sign-off before any edit.
- `apps/core` (`seed_data` command, seed documentation).
- `frontend/` (Pages 6, 13, 15; replaces the legacy sign-in and sign-up pages).

## What exists today (verified in the code)

| Finding | Evidence |
| --- | --- |
| Only three roles; one role per user | `ROLE_HIERARCHY` in `apps/rbac/constants.py`; `User.role` is a single field |
| No date of birth, family or guardian link, consent flags, vetting status, applications, active role or conflict-of-interest data anywhere | Search of all `apps/**/models*.py` finds none |
| `PERMISSION_MATRIX` is documentation only; nothing attaches it to groups, so group permissions are empty | Only `rbac/views.py` reads it |
| `assign_role` and `revoke_role` add and remove the user from the **global** group, which breaks per-organisation role isolation | `apps/rbac/services.py` lines 26 and 48 |
| `request.user_roles` is the user's **global** Django group membership, not the active scoped role. (My first reading, that role checks deny every JWT call, was wrong: `OnboardingGateMiddleware` already authenticates the JWT before `RBACMiddleware` runs. A real-token test still proves it.) | `apps/rbac/middleware.py`, `apps/core/middleware.py` |
| `TenantScopeMiddleware` and `OnboardingGateMiddleware` also read the token claims, and the onboarding gate checks `user.role == "brand"`, a value that no longer exists (roles are learner, teacher, admin), so that gate is dead code | `apps/core/middleware.py` |
| Backend tests run only in Docker, with `pytest --ds=dep.settings.testing --create-db` (the container's own settings point at PgBouncer, which has no test database, so a plain `pytest` errors at setup) | verified by running the seed tests: 17 pass with the flags, 17 error without |
| Login falls back to a manual password check that skips `is_active` and the temporary-password rules, and rejects usernames at the serializer | `apps/identity/views.py` `LoginAPIView`, `LoginSerializer` |
| `User.organization` is required and `create_user` requires an email, so a child without an email cannot be a `User` today | `apps/identity/models.py` |
| The seeded superuser gets a hard-coded default password even in production when `SEED_SUPERUSER_PASSWORD` is unset | `identity/migrations/0003` |
| The older `.kiro/specs/dev` seed-alignment spec has 0 of 46 tasks done | its `tasks.md` |

## User Stories

- As a visitor, I want to choose the door that fits me (learner, parent, expert, teacher, organisation), so that I land in the right sign-up.
- As a returning user, I want to sign in with my email or mobile number, a password or a one-time code, so that I can pick up where I left off.
- As a parent who is also an expert, I want one sign-in with separate workspaces, so that my family and professional lives never mix.
- As a parent, I want my children's profiles and consents held under my family account, so that nobody reaches them without my say.
- As a safeguarding lead, I want the system to refuse the risky combinations (an expert reviewing their own child's work, an uncleared reviewer on a child's work, an under-13 in a community), so that safety does not depend on people remembering.
- As an administrator, I want to see each expert's and teacher's vetting gates, so that I can decide who is cleared.
- As a developer, I want seed users for every role and scenario in the screen spec, so that I can sign in as anyone locally.

## Acceptance Criteria

### Roles and permissions (RBAC)
- [ ] The following roles exist as groups, each with a permission set in code that is applied to the group by a migration or seed (not left empty): `learner`, `parent`, `teacher`, `expert_verifier`, `expert_assessor`, `expert_mentor`, `expert_consultant`, `expert_contributor`, `coordinator`, `org_employer`, `org_sponsor`, `org_school`, and staff groups `vetting_admin`, `scholarship_admin`, `content_manager`, `payments_admin`, `safeguarding_lead`, plus the existing `admin`. (Confirm the list: see Open Questions.)
- [ ] A user can hold several roles at once. Roles granted inside one organisation or workspace never leak into another: granting or revoking a scoped role no longer adds or removes the user from the global group.
- [ ] Role checks work for real JWT requests, not only for tests that force authentication. A test that uses a genuine token proves it, and the active role in the token (not global group membership) decides what a multi-role user can do.
- [ ] Coordinators can only be created by invitation from an admin or an organisation. Admin staff groups can only be granted by `admin`.
- [ ] The existing escalation rule holds: nobody can grant a role or permission above their own level.

### Attribute rules (ABAC)
- [ ] The user record carries what the rules need: date of birth (age and age band are derived, and a date of birth is never returned to other users), account status (`active`, `invited`, `pending_vetting`, `paused`, `suspended`), preferred language, and an optional mobile number that can be used to sign in.
- [ ] A `Family` links one or more parents or guardians to children. A child under 13 is a **profile** inside the family, not a login. A teen aged 13 to 16 is a normal account that can be linked to a parent with mutual consent.
- [ ] Per-child consent flags exist with the defaults in the screen spec (Pages 29 to 32, 59, 60): approve work before it goes to a reviewer (on), weekly summary (on), show on the kids' board (off), let a linked teacher approve schoolwork (off), teen account linking, mentor direct messages, moderated teen groups, public profile, home media sharing. Protections marked "always locked on" in Page 59 cannot be switched off by anyone through the API.
- [ ] Vetting data exists for experts and teachers: the five expert gates (background check, character certificate, police verification, safeguarding training, calibration), the teacher checks (background check, character certificate, police verification, school verification), a `cleared_for_under_17` flag, and a per-gate status (`not_started`, `in_progress`, `needs_documents`, `cleared`, `failed`).
- [ ] One policy function answers "may this person do this to that thing?" using roles and attributes together, and it enforces at least: an expert or teacher cannot act on work from their own child or a declared conflict; only `cleared_for_under_17` reviewers can see under-17 work; under-13 profiles have no community or messaging access; a minor's date of birth and real name are never exposed on public or leaderboard data. Later phases call this function instead of re-implementing the rules.
- [ ] Every denial returns a clear reason code the frontend can show in the coaching voice.

### Sign-in and accounts (Page 13)
- [ ] Sign-in accepts email, username or mobile number with a password. It refuses `suspended`, `paused` and `pending_vetting` accounts with a specific reason, and respects temporary-password expiry.
- [ ] "Send me a one-time code instead" works: a short-lived single-use code is sent and verified, with rate limits and lockout. Delivery is by email now; the mobile (SMS or WhatsApp) channel sits behind an interface and only logs in development until a provider is chosen.
- [ ] "Forgotten your password?" sends a reset link or code and sets a new password; "Keep me signed in on this device" extends the refresh lifetime.
- [ ] Age rules from the page hold: 13 to 16 can sign in alone with a private profile and messaging locked until a parent links them; under-13s cannot sign in at all (they use the family account).
- [ ] Teachers and admins keep MFA. Experts and coordinators get MFA too (see Open Questions).
- [ ] Failed attempts are rate limited per account and per IP, as today, and no response reveals whether an email exists.

### Role onboarding (Page 6)
- [ ] Page 6 shows the header (Already a member? Sign in; Back to home), the eyebrow, "How will you use DEP?", the subtitle, the five role cards with their kickers, descriptions and actions, and the footer note that coordinators join by invitation, all as written in the screen spec.
- [ ] Each card starts the right flow and creates the right records: learner (13 and over) creates a learner account; parent creates a parent account and a `Family`; expert creates an account and an application with the requested kinds of expertise, status `pending_vetting`; teacher creates an account in `pending_vetting` with class features locked; organisation records an interest request (no account yet, as the screen spec says accounts open soon after launch).
- [ ] An existing user can add another role later from Settings (Page 15) without a second account.

### Settings and role switching (Page 15)
- [ ] Page 15 shows the four sections (Settings, Role switch, Notifications, Account and privacy), the "Signed in as" line built from the user's real roles, and one card per role the user holds or can add, each showing its state (Active, Switch to, Add this role).
- [ ] Switching role issues a new access token whose claims carry the active role, and workspaces and notifications stay separate per role. The safeguarding separation text from the screen spec is shown.
- [ ] A verifier who is also a parent is blocked by the system from reviewing their own children's submissions (the rule is enforced in the policy function; the screens that use it arrive in later phases).
- [ ] Notification preferences and the privacy actions (export my data, delete my account) are stored and requested through the API; the export and deletion jobs themselves can be queued as requests in this phase.

### Frontend and quality
- [ ] Pages 6, 13 and 15 follow the DEP design system (trust register, navy primary buttons, coaching voice, no em or en dashes, British English), work in light and dark and in English, Urdu, French and German with right-to-left for Urdu, and meet the keyboard, focus and 44px target rules.
- [ ] The legacy `/sign-in`, `/sign-up`, `/sign-up/user`, `/sign-up/organization` and `/dashboard` pages are replaced or redirected. `ROUTES.join` points to `/join`. The tests for the replaced legacy forms are removed or rewritten with your approval.
- [ ] Error and empty states are kind and say what to do next ("That code didn't work. Let's send you a fresh one.").
- [ ] `frontend`: typecheck, tests and build pass. Backend: the project test command passes, migrations are generated (never hand-edited) and `makemigrations --check` is clean.

### Seed data
- [ ] `make seed-data` is idempotent, runs only outside production for sample users, and creates at least these scenarios from the screen spec, each with a fixed development login:
  - learners: Bilal A. (17+, Lahore), Iqra N., Hina K., and a 13 to 16 teen account linked to a parent
  - family: parent Ayesha Khan (also a verifier and mentor) with children Ali (8, Junior mode) and Zara (14, linked teen account), plus consent flags as on Page 59
  - teachers: Ms Sana (all checks done, approved), Ms Amina (school approval pending), Ms Farah, Mr Kamran (background check running)
  - experts: Imran A., Faisal M., Rabia T., Nadia Q., Omar H., Hassan R., with the vetting gate states in the Page 46 table, and under-17 clearance as on Page 45
  - coordinators: Mahnoor S. (active), Zainab F. (invited)
  - staff: one user per staff group; the Designated Safeguarding Lead included
  - organisations: one employer, one sponsor, one school, plus one pending organisation interest
- [ ] The production seed creates only the admin account, and refuses to run without `SEED_SUPERUSER_PASSWORD`. No default password exists for production.
- [ ] `docs/seed-data.md`, `.env.example` (`SEED_*` variables) and the test fixtures match what the seed creates. The older `.kiro/specs/dev` seed spec is closed as superseded by this one.

## Scope

### In Scope
- Roles, permission sets, scoping fixes, attribute rules and the policy function.
- Models for date of birth and status, family and children, consents, vetting gates, expert and teacher applications, organisation interest, notification preferences, data requests.
- Sign-in, one-time code, password reset, role switching and add-role APIs.
- Pages 6, 13 and 15, with real data from the backend.
- Seed data and its documentation for every role.

### Out of Scope
- The screens that use these records: family dashboard and child management (Phase 6), teacher screens (Phase 7), expert screens (Phase 8), admin vetting and users hub (Phase 9). Their data is seeded here, their UIs come later.
- Choosing and integrating a mobile messaging provider, payments and billing (Phase 5).
- Reviewer matching and the review queue (Phase 8). The conflict rule is enforced in the policy function, but no review queue exists yet.
- Translating API error messages on the backend beyond the reason codes (the frontend translates the codes).

## Dependencies

- Phase 1 foundation (committed as `824adcd`): design system, `next-intl`, shell.
- Email delivery (existing Django mail settings). SMS or WhatsApp provider: not chosen.
- Redis cache already used by RBAC, for permission caches and one-time-code rate limits.

## Open Questions (please answer or accept the default)

1. **Children.** Default: an under-13 is a profile inside a `Family` and cannot sign in; a child's screen opens from the parent's account behind a parent PIN. The alternative (a child `User` with no email) means changing `create_user`, the email requirement and the unique-email rules for a group that never logs in.
2. **Role list.** Is the list above right? In particular: expert kinds as five separate groups (default, because verifiers can sign off levels and assessors cannot), or one `expert` group with flags. And should `teen` be a role? Default: no, teen is an age band on a `learner`, not a role.
3. **Where tenancy sits.** Default: learners, parents, teachers and experts stay in the shared DEP organisation; a `Family` is a new model, not a `BrandAccount`; organisation users use `BrandAccount`, with a sub-type for employer, sponsor or school.
4. **MFA for experts and coordinators.** Default: required, like teachers and admins today.
5. **Mobile sign-in and codes.** Default: build the interface and an email channel now; SMS or WhatsApp is a later integration. Tell me if a provider is already chosen.
6. **Date of birth.** Default: store it (needed for age bands that change over time), never expose it, and show only the age band.
7. **Existing RBAC fixes.** The global-group leak and the use of global groups for `request.user_roles` are in high-risk files. I will reproduce both with a test first and only then change them. **Approved by you** to edit `apps/rbac/services.py`, `apps/rbac/middleware.py` and `apps/identity/models.py`.
8. **Tests.** Backend rules for roles, minors and conflicts are safety-critical, and the repo already has an extensive test suite. Default: write tests for the rules in this spec (role isolation, minor protections, conflict blocks, login refusals, one-time code limits). Say no if you do not want new tests.
9. **Legacy pages and tests.** OK to replace the legacy sign-in and sign-up pages and rewrite their two test files?
10. **Sequencing.** Default: backend first (fixes, models, policy, seed), then the three screens, in one spec with ordered tasks.

## References

- #[[file:docs/dep_screen_specifications.md]] (Pages 6, 13, 15, plus 21, 24, 29 to 34, 45, 46, 49, 59, 60 for the rules)
- #[[file:.kiro/specs/dep-screens-01-foundation/requirements.md]] (roadmap)
- #[[file:apps/rbac/constants.py]]
- #[[file:apps/rbac/services.py]]
- #[[file:apps/rbac/middleware.py]]
- #[[file:apps/identity/models.py]]
- #[[file:apps/identity/views.py]]
- #[[file:apps/core/management/commands/seed_data.py]]
- #[[file:.kiro/specs/dev/requirements.md]]
