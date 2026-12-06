# Tasks: DEP Screens, Phase 3B: Learner flow

**Spec ID:** dep-screens-03b-learner-flow
**Date:** 2026-10-29
**Status:** Complete

Requirements: #[[file:.kiro/specs/dep-screens-03b-learner-flow/requirements.md]]
Design: #[[file:.kiro/specs/dep-screens-03b-learner-flow/design.md]]
Handoff and rules: #[[file:docs/dep-screens-handoff.md]]

Shorthand (repo root unless `<FE>`):
- `<T>` = `docker compose exec -T web pytest --ds=dep.settings.testing`. Add `--create-db` after any migration change. One pytest session at a time (shared test database). Redirect output to a file in `$env:TEMP` and read it.
- `<M>` = `docker compose exec -T web python manage.py`
- `<FE>` = run inside `frontend/`
- Requirement tags: **Foundation**, **Dashboard**, **Paths**, **Check**, **Submissions**, **Achievements**, **Board**, **Credentials**, **Profile**, **Kids**, **Cross** (cross-cutting).

Constraints for every task and every sub-agent prompt:
- Run only the tests named in a task. No whole-suite run.
- Migrations are generated with `makemigrations`, read before applying, never hand-written or edited once applied. The one exception is `0002_periodic_task`, a data migration created with `makemigrations learning --empty` (precedent: `apps/core/migrations/0004_seed_periodic_tasks.py`).
- Approved edits to shared files, and only these: `dep/settings/base.py` (`"apps.learning"` in `INSTALLED_APPS`, `LEARNING_REVIEW_QUOTA_PER_MONTH = 8`, `LEARNING_BOARD_MIN_CITY = 5`), `dep/urls_v1.py` (one `learn/` line), `apps/core/management/commands/seed_data.py` (one registry tuple, after `people`). Do not edit `apps/identity` or `apps/catalog` models, `Dockerfile`, `docker-compose*.yml`, `docker/nginx/*`, or applied migrations.
- Use `django.utils.timezone.now()`, `.objects` (soft-delete aware), the flat error helpers in `apps/identity/api_errors.py`, `apps.rbac.policy.public_identity()` for anyone else's identity, and `IdentityRateThrottle` for throttles.
- Every learner query starts from `request.user`. No endpoint takes a user id. A record that is not yours returns 404.
- Never log submission content, notes, PINs, codes in bulk, email or phone.
- Backup first: `pg_dump -Fc` of the dev database into `$env:TEMP` (never into the repo) before any `migrate`.
- Frontend: tokens only, logical CSS properties, British English, coaching voice, no em or en dashes, no emoji, no gradients, catalogue parity for en, ur, fr, de. `generateMetadata` uses `getTranslations("Namespace")` without a locale argument. Momentum (coral) only for a learner's own forward step, progress fills, the level ring and flames. Errors use `critical` with words and an icon. Kids pages always light.
- Each page: one `h1`, labelled landmarks, visible focus, 44px targets, state never by colour alone, no `dangerouslySetInnerHTML`.
- There is no PUT or DELETE in `lib/api.ts`; writes use POST or PATCH.
- Read before writing and note the answer in the task: `NotificationPreference` field names (`apps/identity/models_security.py`); the `_Context` constructor in `apps/identity/seed_people.py`; how `lib/catalog.ts` builds the server-side backend URL; `RetryableTask` usage in `apps/support/tasks.py`; how `JoinForm.tsx` chooses its landing route; the skill detail page CTA block.
- Hook interception: writes outside `.kiro` may be intercepted. For new or own non-generated, non-high-risk files, resend the identical call; verify each file exists afterwards (tsc or a read).

## Pre-Implementation

- [x] Requirements approved (defaults taken for all ten open questions)
- [x] Design approved
- [x] Dev database backup taken (task 1.4)

## Execution batches

| Batch | Tasks | Mode | Why |
| --- | --- | --- | --- |
| A | 1 | Sequential | App, models, migrations, backup and migrate |
| B | 2 | Sequential | Pure services and their tests |
| C | 3 | Sequential | Part 1 API, tasks, admin |
| D | 4 | Sequential | Part 1 seed, seed the dev database |
| E | 5 | Sequential | Part 1 frontend foundations and English messages |
| F | 6.1 to 6.8 | Parallel, one agent per group (files do not overlap) | Pages read only messages, `lib/learn.ts` and shared components |
| G | 7, 8 | `ur`, `fr`, `de` in parallel, then verification | Keys are settled after F |
| H | 9 | Sequential | Part 1 commit (one commit per file) |
| I | 10 | Sequential | Part 2 backend: credentials, leaderboard, profile, public, kids |
| J | 11 | Sequential | Part 2 seed |
| K | 12 | Sequential | Part 2 frontend foundations and English messages |
| L | 13.1 to 13.6 | Parallel, one agent per group | Part 2 pages |
| M | 14, 15 | Translations in parallel, then verification | |
| N | 16, 17 | Sequential | Docs, then Part 2 commit and final report |

## 1. App, models and migrations

- [x] 1.1 Create `apps/learning` (`__init__.py`, `apps.py`, `admin.py` stub, `services/__init__.py`, `tests/__init__.py`). Approved shared edits: `"apps.learning"` in `INSTALLED_APPS`, the two settings constants, the `learn/` URL line (urls file added in 3.1; add the line then).
  - _Requirements: Foundation, Cross_
- [x] 1.2 `apps/learning/models.py`: `LearnerProfile`, `Enrolment` (with the exactly-one-learner `CheckConstraint` and unique constraints), `LessonProgress`, `CheckQuestion`, `CheckResult`, `ReviewSet`, `ReviewSchedule`, `Submission`. `models_points.py`: `PointsEntry`, `ActivityWeek`, `StreakAward`, `BadgeAward`. `models_public.py`: `Credential` (immutable code, format validator), `Outcome`, `Notification`. Import all three modules from `models.py` so Django sees them. Indexes and uniques as in the design.
  - _Requirements: Foundation, Paths, Check, Submissions, Achievements, Credentials, Profile_
- [x] 1.3 `<M> makemigrations learning`, read `0001_initial.py`, then `<M> makemigrations learning --empty -n periodic_task` and fill the data migration (crontab Monday 00:10 UTC, `PeriodicTask` for `apps.learning.tasks.weekly_streak_rollover`, reverse removes it; dependency on `django_celery_beat` as in core 0004).
  - _Requirements: Cross_
- [x] 1.4 Backup: `pg_dump -Fc` to `$env:TEMP\dep_backup_phase3b.dump`, then `<M> migrate`, then `<M> makemigrations --check --dry-run`.
  - _Requirements: Cross_
- [x] 1.5 `apps/learning/admin.py`: register every model with sensible list display, filters and search; read-only `code` and `source_key`; `CredentialAdmin` revoke action (reason required, sets `revoked_at`); `SubmissionAdmin.save_model` calls `finalise_scored` (wired in 3.4 once the service exists; leave a clear import).
  - _Requirements: Credentials, Submissions_

## 2. Services and pure logic

- [x] 2.1 `levels.py`: `LEVELS`, `level_for(orbits, finished_paths)`, `to_next(orbits, finished_paths)`, ring percent. Test `tests/test_levels.py` (monotonic, paths needed from level 4, top level full).
  - _Requirements: Dashboard, Achievements_
- [x] 2.2 `services/progress.py`: unit ordering (level, serial, title, as in the catalog serializer), unlock rule (previous unit at least 3 stages), `complete_stage`, unit and path percent (floor formulas), enrolment completion, `get_or_create_progress`. `services/quota.py`: month count and limit. `tests/test_quota.py`, progress cases in `tests/test_progress_api.py` later.
  - _Requirements: Paths, Submissions_
- [x] 2.3 `services/points.py`: `award` (idempotent on `source_key`), totals, week gain, `finalise_scored` (grade band, Orbits by band, credential issue, badge, notification, stage 4, enrolment completion, level-up badge; passing mark 70; below 70 sets `needs_work` and awards nothing). `services/notify.py` (respects `NotificationPreference`, `safety` always on). `tests/test_points.py`, `tests/test_notifications.py`.
  - _Requirements: Achievements, Cross_
- [x] 2.4 `services/streaks.py`: `record_activity`, `current_streak`, milestone detection. `tests/test_streaks.py` (alive rule, gap resets, milestones exact, idempotent rollover logic).
  - _Requirements: Achievements_
- [x] 2.5 `services/credentials.py`: `generate_code` (alphabet from the design, retry on collision), `normalise_code`, `format_code`, `public_record`. `prechecks.py`: the rule list (content present, original work hash, note present, HTML tag balance, objective questions not applicable). `tests/test_credentials.py` (format, uniqueness, immutability, normalisation, record shape), `tests/test_prechecks.py`.
  - _Requirements: Credentials, Submissions_
- [x] 2.6 Run: `<T> --create-db apps/learning/tests -p no:cacheprovider -W ignore` (levels, quota, points, notifications, streaks, credentials, prechecks). All pass.
  - _Requirements: Cross_

## 3. Part 1 API, tasks and admin wiring

- [x] 3.1 `permissions.py` (`IsActiveLearner`), `throttling.py` (`submit` 10/hour; reads `LEARNING_THROTTLE_RATES` with code defaults), `serializers.py` (input validation with size limits: note 2,000, content 50,000; rating 1..5; answers shape), `urls.py`, the `learn/` line in `dep/urls_v1.py`.
  - _Requirements: Foundation, Cross_
- [x] 3.2 `views.py` part A: `dashboard/`, `paths/` (list, enrol), `paths/<slug>/`, `lessons/<id>/`, `lessons/<id>/complete-stage/`. Dashboard payload exactly as in the design. Test `tests/test_progress_api.py` (payload shape, enrol idempotent, unlock 409, stage rules, IDOR 404).
  - _Requirements: Dashboard, Paths_
- [x] 3.3 `views.py` part B: `check/<slug>/` (GET without answers, POST stores result and pacing), `reviews/<id>/` (GET, POST reschedule). Test `tests/test_check_review_api.py` ("I don't know yet" not penalised, pacing never removes units, results private, intervals).
  - _Requirements: Check_
- [x] 3.4 `views.py` part C: `submissions/` (list with quota, counts, average, filter), `POST submissions/` (quota 409, unit lock 409, minors with guardian-approval consent 403, sizes, attempt number, 202, completes stage 3, enqueues pre-check), `submissions/<id>/`, `feedback-rating/`. `achievements/`, `notifications/` (list, unread count, mark read, read all). Wire `finalise_scored` into the admin. Test `tests/test_submissions_api.py`, `tests/test_notifications.py` additions.
  - _Requirements: Submissions, Achievements, Foundation_
- [x] 3.5 `tasks.py`: `run_precheck` (idempotent, status guard, retries, no content in logs) and `weekly_streak_rollover` (idempotent per run). Test `tests/test_tasks.py` with eager execution. Confirm both are registered: `<M> shell` listing `app.tasks` keys.
  - _Requirements: Submissions, Achievements, Cross_
- [x] 3.6 Run: `<T> apps/learning/tests/test_progress_api.py apps/learning/tests/test_check_review_api.py apps/learning/tests/test_submissions_api.py apps/learning/tests/test_tasks.py apps/learning/tests/test_notifications.py -p no:cacheprovider -W ignore`. All pass. `get_diagnostics` on `apps/learning`.
  - _Requirements: Cross_

## 4. Part 1 seed

- [x] 4.1 `seed_learning.py` part 1: no-op in production; catalog top-up (HTML 13 lessons with description, goal, instructions; Email HTML 6; kids course 2; all tagged `sample-learning:`), starting-check questions, three review sets, Bilal (profile, enrolments, progress to land 62% and 15%, ledger 1,240 and 385, activity and streak awards, in-review Café submission with exact Page 55 content and note and three flagged rubric checks, verified contact-form and portfolio submissions with credentials DEP-9F2L-T4RB and DEP-3RWP-K6HN, quick reviews due, two notifications, outcomes), Hina (Page 3 submissions and quota 7 of 8), Iqra (credential DEP-7K3Q-M9TX). Reverse removes tagged rows only.
  - _Requirements: Dashboard, Submissions, Achievements, Check_
- [x] 4.2 `seed_data.py`: add the `learning` registry tuple after `people`.
  - _Requirements: Cross_
- [x] 4.3 Tests `tests/test_seed_learning.py` (part 1 cases: Bilal 1,240 Orbits, level 3, 62% and 15%, 4-week streak, Café in review, two credentials, Hina's numbers, idempotent second run, production no-op, reverse leaves other data). Run it with `apps/core/tests/test_seed_data_command.py`.
  - _Requirements: Cross_
- [x] 4.4 `<M> seed_data` against the dev database. Restart `web`, `celery-worker`, `celery-beat`. Smoke through nginx with `curl.exe`: sign in as `bilal.a`, call `dashboard/`, `submissions/`, `achievements/`; check the periodic task exists in beat.
  - _Requirements: Cross_

## 5. Part 1 frontend foundations

- [x] 5.1 `lib/routes.ts` additions (Part 1 builders), `lib/landing.ts` (role to landing path) with a test, `lib/levels.ts`, `lib/ordinal.ts` (test in 5.1 or 12.1), `lib/learn.ts` (types and calls for Part 1), `lib/useApi.ts` (`useApi`, `useAction`). Tests: `landing.test.ts`, `levels.test.ts`.
  - _Requirements: Foundation_
- [x] 5.2 `styles/learner.css` imported in `[locale]/layout.tsx` next to the others. Tokens only, logical properties.
  - _Requirements: Foundation_
- [x] 5.3 `(learner)/layout.tsx`, `components/learner/shell/` (`LearnerShell`, `LearnerTopBar`, `BellButton`, `AvatarMenu`, `SampleBanner`, footer). `noindex`. Role check with a kind notice that links to `/settings/roles`.
  - _Requirements: Foundation_
- [x] 5.4 Small edits: `SignInForm.tsx` and `JoinForm.tsx` use `landingFor(role)` as the default when there is no safe `next`; skill page gets `AddPathButton` for signed-in learners (component built in 6.3).
  - _Requirements: Foundation, Paths_
- [x] 5.5 English messages for Part 1 in `messages/en.json`: `Learner`, `Submissions`, `Achievements` (shell, dashboard, paths, lesson, check, review, notifications, submissions, achievements). Coaching voice, typographic apostrophes, `[timescale to confirm]`, `[copy to confirm]` for drafted questions and lesson text. Merge with a script in `$env:TEMP`, not by hand. Keys are final after this task; later tasks may not add keys without telling me.
  - _Requirements: Cross_

## 6. Part 1 pages (batch F, parallel agents)

Each agent gets its screen spec text, the catalogue keys, the design section, the API shapes and the constraints above.

- [x] 6.1 Today `(learner)/learn/page.tsx`: `components/learner/dashboard/*` (Greeting, LevelCard, ResumeCard, UnitChecklist, QuickReviews, WaitingForVerifier, PathCards, EmptyToday).
- [x] 6.2 Submissions list and detail, and the submit form: `learn/submissions/page.tsx`, `learn/submissions/[id]/page.tsx`, `learn/submissions/new/page.tsx`, `components/learner/submissions/*` including `CodeBlock`.
- [x] 6.3 My paths, path detail, `AddPathButton`: `learn/paths/page.tsx`, `learn/paths/[slug]/page.tsx`, `components/learner/paths/*`.
- [x] 6.4 Lesson page: `learn/lessons/[id]/page.tsx`, `components/learner/lesson/*`.
- [x] 6.5 Starting check: `learn/check/[slug]/page.tsx`, `components/learner/check/*`.
- [x] 6.6 Quick review: `learn/reviews/[id]/page.tsx`, `components/learner/review/*`.
- [x] 6.7 Achievements: `learn/achievements/page.tsx`, `components/learner/achievements/*`.
- [x] 6.8 Notifications: `learn/notifications/page.tsx`, `components/learner/notifications/*`.
- [x] 6.9 After the batch: `get_diagnostics` on every new file, then `<FE> npx tsc --noEmit`. Fix integration problems myself; do not re-dispatch for small fixes.

## 7. Part 1 translations (batch G, three parallel agents)

- [x] 7.1 `messages/ur.json`: Part 1 namespaces; plain Urdu register, numerals and codes handled, placeholders unchanged
- [x] 7.2 `messages/fr.json`: Part 1 namespaces
- [x] 7.3 `messages/de.json`: Part 1 namespaces, gender-neutral role nouns

## 8. Part 1 verification

- [x] 8.1 `<FE> npx tsc --noEmit`, `npx vitest run src/lib src/i18n`, `npm run build` pass; every new route builds.
- [x] 8.2 Static checks: no physical-direction CSS, no Google font hosts, no gradients, no emoji, no em or en dashes in `messages` and `src`, no `dangerouslySetInnerHTML`.
- [x] 8.3 `next start` on its own port against the Docker backend. Headless Chrome screenshots signed in as `bilal.a` and `hina.k`: Today, Submissions (list, detail), Paths, Lesson, Check, Review, Achievements, Notifications; English and Urdu, light and dark, desktop and 360px. View each. Compare Today against the supplied screenshot.
- [x] 8.4 Scripted browser run (outside the repo, paced under the nginx auth limit): sign in lands on `/learn`; add a path and take the starting check with "I don't know yet"; complete stage 1 of a lesson; submit a project; see it in the list with a pre-check moving to In review; open the detail; rate feedback; a second learner gets 404 on the first learner's submission URL; signed-out visit shows the sign-in prompt. Stop `next start` afterwards.
- [x] 8.5 `get_diagnostics` on new and edited files; `<M> makemigrations --check --dry-run`; run the Part 1 backend tests once more.

## 9. Part 1 commit (one commit per file)

- [x] 9.1 List changed and new paths under `apps/learning`, `apps/core/management/commands/seed_data.py`, `dep/settings/base.py`, `dep/urls_v1.py`, `frontend/src`, `frontend/messages`, `.kiro/specs/dep-screens-03b-learner-flow/`. Do not stage `.next`, `node_modules`, `__pycache__`, dumps, `.kiro/steering/DEP_Front_end_Design_System_and_checklist.md`, `docs/dep_screen_specifications.md` or `.kiro/specs/catalog-course-module-models/*`.
- [x] 9.2 Commit each file alone with a conventional message that names what changed in that file (for example `feat(learning): add submission model and review states`, `chore(learning): add initial migration`, `feat(frontend): add learner dashboard level card`), in order: models and migrations, backend code, tests, seed, settings and URLs, frontend lib, styles, components, pages, messages, specs. Foreground loop, one file at a time, stop on the first failure. Do not push.
- [x] 9.3 Verify: one file per commit, `git status` shows only excluded files, tree equals the pre-commit tree.

## 10. Part 2 backend

- [x] 10.1 `services/leaderboard.py` and `GET leaderboard/`: bands, scopes (city, province, pakistan, gender, skill, improved), name styles, place rules (minimum city count, province fallback, no location on gender view for under-17s), exclusion of under-13s, viewer row and standing, 60 s cache with hashed keys. Test `tests/test_leaderboard.py` (properties 4 and 6 of the design).
  - _Requirements: Board_
- [x] 10.2 Credentials: `GET credentials/`, `PATCH credentials/<id>/` (max 3 featured, verified only), public `GET verify/<code>/` (`views_public.py`, no auth, `verify` throttle, identical not-found shape, revoked minimal, 30 s cache, minors by system username). Test `tests/test_credentials.py` additions (shape, throttle, no leaked fields).
  - _Requirements: Credentials_
- [x] 10.3 Profile: `GET/PATCH profile/` (age rule for going public, parent switch for 13 to 16, headline and summary length limits, plain text), `PATCH outcomes/<id>/`, public `GET profiles/<username>/` (same 404 for every refusal, only public fields, 60 s cache). Tests `tests/test_profile_api.py`, `tests/test_public_profile.py`.
  - _Requirements: Profile_
- [x] 10.4 Kids: `permissions.IsGuardianOfChild`, `views_kids.py` (`kids/`, `kids/<username>/`, child `complete-stage`, `grown-up/` PIN with cache counter and lockout). Test `tests/test_kids_api.py` (guardian only, other family 404, PIN lockout, progress private).
  - _Requirements: Kids_
- [x] 10.5 Run the Part 2 tests: `<T> apps/learning/tests/test_leaderboard.py apps/learning/tests/test_credentials.py apps/learning/tests/test_profile_api.py apps/learning/tests/test_public_profile.py apps/learning/tests/test_kids_api.py -p no:cacheprovider -W ignore`. `get_diagnostics` on new files.

## 11. Part 2 seed

- [x] 11.1 `seed_learning.py` part 2: 15 adult leaderboard learners with the Page 43 numbers (city, province, gender, name style, ledger `sample_balance`), six under-17 board learners in sample families (five Lahore, one Karachi, consent on), Page 18 credentials (DEP-4H2N-Q8WD revoked, DEP-2M7B-W5QF and DEP-5R8T-2LXC for Zara; DEP-6C4M-P2VR and DEP-7K3Q-M9XT absent), Bilal's featured work and visibility, Ali's enrolment, two kids lessons, three stickers, Family FA-1032 PIN `2468` (printed as a sample in the seed notes). Reverse removes tagged rows and the extra `@dep.local` users.
  - _Requirements: Board, Credentials, Profile, Kids_
- [x] 11.2 Extend `tests/test_seed_learning.py` (Bilal ranks 14th in 17 and over, board size, under-17 city shows for Lahore and province for Karachi, Page 18 codes resolve as designed, Ali's sticker count, PIN works). Run it with `apps/core/tests/test_seed_data_command.py`.
- [x] 11.3 `<M> seed_data`; restart services; `curl.exe` smoke: `verify/DEP-7K3Q-M9TX/`, `verify/DEP-4H2N-Q8WD/`, `verify/DEP-7K3Q-M9XT/`, `leaderboard/` as Bilal and as Zara, `profiles/bilal.a/`, `kids/BraveOtter08/` as `ayesha.khan`.

## 12. Part 2 frontend foundations

- [x] 12.1 `lib/routes.ts` additions (Part 2 builders), `lib/credentialCode.ts` and `lib/ordinal.ts` with tests, `lib/learn.ts` additions (leaderboard, credentials, profile, kids, and server fetchers for `verify` and `profiles`).
- [x] 12.2 `styles/verify.css`, `styles/kids-space.css`, imported in the locale layout.
- [x] 12.3 `(kids)/layout.tsx` (forces light, `RequireSession`), `components/kids/` shell parts.
- [x] 12.4 English messages for Part 2: `Leaderboard`, `Credentials`, `LearnerProfile`, `PublicProfile`, `KidsSpace`. Merge by script. Keys final after this task.
- [x] 12.5 Settings account page: child space links for guardians from `GET kids/`.

## 13. Part 2 pages (batch L, parallel agents)

- [x] 13.1 Leaderboards: `(learner)/learn/leaderboards/page.tsx`, `components/learner/leaderboard/*`.
- [x] 13.2 Credentials list: `learn/credentials/page.tsx`, `components/learner/credentials/*`.
- [x] 13.3 Public verification: `(public)/verify/page.tsx`, `(public)/verify/[code]/page.tsx`, `components/verify/*`.
- [x] 13.4 Profile customiser: `learn/profile/page.tsx`, `components/learner/profile/*`.
- [x] 13.5 Public profile: `(public)/profile/[username]/page.tsx`, `components/verify/PublicProfileView`.
- [x] 13.6 Child space: `(kids)/kids/[username]/page.tsx`, `components/kids/*` (`ReadToMe`, `PinPad`, `StickerShelf`, `SafetyLine`).
- [x] 13.7 After the batch: `get_diagnostics`, `<FE> npx tsc --noEmit`.

## 14. Part 2 translations (batch M, three parallel agents)

- [x] 14.1 `messages/ur.json` Part 2 namespaces
- [x] 14.2 `messages/fr.json` Part 2 namespaces
- [x] 14.3 `messages/de.json` Part 2 namespaces

## 15. Part 2 verification

- [x] 15.1 `<FE> npx tsc --noEmit`, `npx vitest run`, `npm run build` pass.
- [x] 15.2 Static checks as in 8.2, plus no real names or photos in any minor's public view.
- [x] 15.3 Screenshots (English and Urdu, light and dark, desktop and 360px): Leaderboards as Bilal and as Zara, Credentials list, `/verify` empty, verified, revoked and not found, `/verify/DEP-7K3Q-M9TX`, Bilal's customiser, `/profile/bilal.a`, `/profile/bluecomet27` (404), kids space as `ayesha.khan`. View each.
- [x] 15.4 Scripted browser run: code lookup of a typo and a good code; toggle a visibility switch and see the public profile change; hide the profile and see the 404; leaderboard filter change; PIN pad wrong then right; second family cannot open Ali's space. Stop `next start` afterwards.
- [x] 15.5 `get_diagnostics`, `<M> makemigrations --check --dry-run`, rerun all `apps/learning` tests once, and `apps/core/tests/test_seed_data_command.py`.

## 16. Docs and close-out

- [x] 16.1 `docs/seed-data.md`: learning section (what is seeded, sample PIN, sample Orbits, tagging, production no-op, `make seed-data`), execution order list with `learning` after `people`, reverse notes.
- [x] 16.2 Update `docs/dep-screens-handoff.md` status table (3B done, what exists now, new placeholders and gaps such as the signed-in public header).
- [x] 16.3 Tick every task, set the status line, add an "As built" section to `design.md` for each deviation.
- [x] 16.4 Ask you: update steering files? Convert patterns into skills?

## 17. Part 2 commit and final report

- [x] 17.1 Repeat 9.1 to 9.3 for the Part 2 and docs changes (one commit per file, no push).
- [x] 17.2 Final report: what was built, test counts, `[to confirm]` placeholders (review turnaround, level thresholds, drafted check questions and lesson text, sample PIN), spec conflicts and how each was treated, native-review notes for ur, fr and de, known gaps (public header has no signed-in state; minors cannot submit until Phase 6; scoring by admin until Phase 8; weeks start Monday UTC).

## Follow-ups (not part of this phase)

- Signed-in state on the public header and a server-side session.
- Expert review and scoring screens (Phase 8) call `finalise_scored`.
- Guardian approval of minors' submissions, family PIN setup and the grown-up area (Phase 6).
- Teacher tasks in the child space (Phase 7).
- Outcome creation and confirmation (Phase 10).
- Plan-based review quota and the Plan and billing tab (Phase 5).
- Pakistan-time week boundary for streaks.
- File upload for submissions and an AI-assisted pre-check.
