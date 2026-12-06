# Design: DEP Screens, Phase 3B: Learner flow

**Spec ID:** dep-screens-03b-learner-flow
**Date:** 2026-10-29
**Status:** Draft

## Overview

All learner data lives in a new Django app, `apps/learning`. It reads the Phase 3A catalog (`Course` is a path, `CourseModule` is a unit or lesson) and the Phase 2 identity and family models, and changes neither. The frontend gets a signed-in `(learner)` route group, a `(kids)` group, and three public server-rendered routes (`/verify`, `/verify/[code]`, `/profile/[username]`).

Decisions in short:

- **One app, about 16 tables.** Small modules instead of one long `models.py`: `models.py` (profile, enrolment, progress, check, review, submission), `models_points.py` (ledger, activity, streaks, badges), `models_public.py` (credential, outcome, notification).
- **A learner is a `User`, except where a child has no login.** Only `Enrolment`, `LessonProgress` and `BadgeAward` can belong to a `ChildProfile` instead (exactly one of `user` or `child`, enforced by a `CheckConstraint`). Everything else is user-only.
- **Flat JSON responses and flat errors**, like the identity endpoints (`FlatAPIException`, `flat_error`), under `/api/v1/learn/`. One aggregated `dashboard/` call serves the dashboard so the page needs one request.
- **The ledger is the source of truth** for Orbits and Momentum points. Level, totals and "this week" are derived. A unique `source_key` makes every award idempotent.
- **Scoring is not built here.** `finalise_scored(submission)` is the single service that issues the credential, the Orbits, the badge and the notification. Admin and seeds call it now; Phase 8's review screens will call it later.
- **Client-side data loading** for signed-in pages (`authedGet` in a small `useApi` hook), because the session is client-only (HttpOnly refresh cookie, token in memory). Public pages fetch on the server like the Phase 3A catalog.

## Part split

| Part | Backend | Frontend |
| --- | --- | --- |
| 1 | models, levels, services (progress, points, streak, quota, pre-check), dashboard, paths, lessons, check, reviews, submissions, achievements, notifications APIs, tasks, seed part 1 | learner shell, Today, My paths, path, lesson, check, quick review, Submissions, submission detail, Achievements, notifications, Add path button, sign-in landing |
| 2 | credentials, leaderboard, profile, public profile, kids and PIN APIs, seed part 2 | Leaderboards, Credentials list, `/verify`, `/verify/[code]`, profile customiser, `/profile/[username]`, kids space, settings link to children |

Both parts share one migration set: Part 1 creates all tables so Part 2 needs only code and seed. I commit between parts.

## Database Changes

New app `apps/learning`, all models on `BaseModel` (UUID key, timestamps, soft delete; read with `.objects`). Tables are created by `makemigrations learning` (never hand-written), then I read the file.

### Models (`models.py`)

| Model | Key fields | Notes |
| --- | --- | --- |
| `LearnerProfile` | `user` 1:1, `city`, `province` (choices: punjab, sindh, kpk, balochistan, ict, gb, ajk), `gender` (female, male, undisclosed), `headline`, `summary`, `goals` (list of codes), `board_name_style` (first_initial, initials, private), `public_profile`, `about_public`, `goals_public` (default false), `skills_public` (default false), `open_to_opportunities`, `is_sample` | Created on first use. City, province and gender live here, not on `User`. |
| `Enrolment` | `learner_user` or `learner_child`, `course` FK, `status` (active, paused, complete), `pacing` (steady, standard, quick, blank), `started_at` | Unique per learner and course. `complete` is set when every lesson has 4 stages done. |
| `LessonProgress` | `enrolment` FK, `lesson` FK (`CourseModule`), `completed_stages` 0..4, `stage_percent` 0..100 | Unique per enrolment and lesson. Current stage = `min(completed_stages + 1, 4)`. |
| `CheckQuestion` | `course` FK, `position`, `prompt`, `options` (list of `{id, text, correct}`), `is_sample` | Six per path. "I don't know yet" is added by the API and is never stored as an option. |
| `CheckResult` | `user`, `course`, `answers`, `correct`, `unsure`, `pacing`, `taken_at` | Private to the user. |
| `ReviewSet` | `course` FK, `title`, `questions` (list of `{id, prompt, options[], correct}`), `minutes` | Content for quick reviews. |
| `ReviewSchedule` | `user`, `review_set` FK, `due_at`, `last_done_at`, `interval_days`, `last_score` | Due when `due_at <= now`. Interval steps 3, 7, 14, 30 days after good scores, reset to 3 after a poor one. |
| `Submission` | `user`, `course`, `lesson` FK, `project_title`, `attempt`, `note`, `content`, `status` (sent, precheck, in_review, scored, needs_work), `precheck` (list of `{key, state}`), `rubric_checks` (list of `{label, state, note}`), `criteria` (list of `{name, got, out_of}`), `score`, `grade_band`, `feedback`, `reviewer` FK (null), `reviewer_label`, `feedback_rating` 1..5 null, `sent_at`, `precheck_at`, `in_review_at`, `feedback_at`, `scored_at` | Unique per user, lesson and attempt. Passing mark 70: a finalised score below 70 sets `needs_work`. |

### Models (`models_points.py`)

| Model | Key fields | Notes |
| --- | --- | --- |
| `PointsEntry` | `user`, `kind` (orbit, momentum), `amount`, `reason` (verified_submission, stage_done, review_done, submission_sent, sample_balance), `source_key` unique, `submission` FK null | Orbits only with reason `verified_submission`, or `sample_balance` when `LearnerProfile.is_sample` is true. Index on (`user`, `kind`, `created_at`). |
| `ActivityWeek` | `user`, `week_start` (Monday, UTC), `count` | Unique per user and week. Written by stage, review and submission actions. |
| `StreakAward` | `user`, `milestone` (1w, 4w, 12w, 6m, 1y), `times`, `last_run_start` | Unique per user and milestone. The weekly task increments `times` once per run. |
| `BadgeAward` | `learner_user` or `learner_child`, `kind` (module, streak, level, sticker), `code`, `title`, `detail` (JSON), `awarded_at`, `source_key` unique | Stickers for the child space use `kind=sticker`. |

### Models (`models_public.py`)

| Model | Key fields | Notes |
| --- | --- | --- |
| `Credential` | `user`, `submission` 1:1, `course`, `level`, `project_title`, `artifact`, `grade_band` (pass, merit, distinction), `score`, `evaluator_label`, `code` unique, `status` (verified, revoked), `issued_at`, `revoked_at`, `revoked_reason`, `is_public`, `is_featured` | `code` matches `DEP-XXXX-XXXX` from the alphabet `ABCDEFGHJKLMNPQRSTUVWXYZ23456789` (no I, O, 0, 1). `save()` refuses to change an existing code. Grade bands: Pass 70 to 79, Merit 80 to 89, Distinction 90 and over. |
| `Outcome` | `user`, `title`, `kind` (paid_work, community_service), `hours` null, `confirmed_by_label`, `status` (confirmed, being_checked), `is_public` | Read-only in this phase; Phase 10 adds creation and confirmation. |
| `Notification` | `user`, `topic`, `title`, `body`, `link_path`, `read_at` | `notify()` skips a topic the user has switched off, except `safety`. Index on (`user`, `read_at`). |

### Migrations

- `0001_initial`: all tables above, from `makemigrations`.
- `0002_periodic_task`: a data migration, created with `makemigrations learning --empty` and following the precedent of `apps/core/migrations/0004_seed_periodic_tasks.py`. It creates one `django_celery_beat` crontab (Monday 00:10 UTC) and a `PeriodicTask` for `apps.learning.tasks.weekly_streak_rollover`, and removes it on reverse. It is a data migration, so it runs in production too.

### Seeds

`apps/learning/seed_learning.py` with `seed_learning` and `reverse_learning`. Registry tuple `("learning", "apps.learning.seed_learning", "seed_learning", "reverse_learning")` goes after `people`. It is a no-op in production. Everything it creates is tagged (`is_sample`, `source_key` prefix `seed:`, lessons tagged `edu_job_slug="sample-learning:<course>:<n>"`), and the reverse removes only tagged rows, then its extra `@dep.local` users. It reuses the `_Context.person` helper from `seed_people` for users. Details are in "Seed content".

## API Changes

Prefix `/api/v1/learn/`, one line in `dep/urls_v1.py` (`path("learn/", include("apps.learning.urls"))`). Flat JSON bodies. Errors use `flat_error(status, code, detail)` with kind wording. Learner views use `IsAuthenticated` plus `IsActiveLearner` (the JWT `active_role` claim is `learner`). IDs in URLs are UUIDs; a record that is not yours returns 404, never 403, so existence is not leaked.

### Part 1: learner

| Method and path | Purpose | Notes |
| --- | --- | --- |
| `GET dashboard/` | One payload for Today | `profile` (name, is_sample), `level` (n, name, orbits, to_next, paths_needed), `streak` (weeks, label), `resume` (path, level, unit n of m, lesson id and title, stage, unit_percent, stages[4] with state), `reviews_due[]`, `waiting` (latest in-review submission), `latest_verified`, `paths[]` (slug, title, percent), `unread` |
| `GET paths/` , `POST paths/` | List enrolments; enrol with `{course_slug}` | `POST` is idempotent (201 new, 200 existing). Only `available` skill and path items can be added. Returns `needs_check` so the UI can offer the starting check. |
| `GET paths/<slug>/` | Units in order | Each: lesson id, title, level, minutes, stages done, locked flag |
| `GET lessons/<id>/` | Lesson page data | Goal, instructions, description, minutes, stage tracker. 404 unless in the learner's enrolment. 409 `unit_locked` if the previous unit has fewer than 3 stages done. |
| `POST lessons/<id>/complete-stage/` | Finish stage 1 or 2 | Stage 3 completes when a submission is created. Stage 4 completes only in `finalise_scored`. Awards Momentum and records activity. |
| `GET check/<slug>/` , `POST check/<slug>/` | Starting check | `GET` omits `correct`. `POST {answers: [{question, option|null}]}` stores the result, sets `Enrolment.pacing`, returns the pacing and a friendly summary. `null` is "I don't know yet". |
| `GET reviews/<id>/` , `POST reviews/<id>/` | Quick review | `POST {answers}` returns score, awards Momentum, reschedules. |
| `GET submissions/` | List, quota, tab counts, average | `?status=` filters (all, in_progress, needs_work, scored) |
| `POST submissions/` | Submit for review | `{lesson, note, content}`. Checks quota (409 `review_quota_reached`), unit unlocked, attempt number, size (note 2,000, content 50,000 characters), consent for minors. Creates `sent`, completes stage 3, enqueues `run_precheck`. Returns 202. |
| `GET submissions/<id>/` | Detail (Page 55) | Includes content with line count, note, status steps, precheck, rubric checks, criteria, feedback |
| `POST submissions/<id>/feedback-rating/` | `{rating: 1..5}` | Only on a scored or needs-work submission |
| `GET achievements/` | Page 26 | Level, orbits and week gain, momentum, streak milestones, recent badges, leaderboard slice |
| `GET notifications/` , `GET notifications/unread-count/` , `POST notifications/<id>/read/` , `POST notifications/read-all/` | Bell | List is newest first, capped at 50 |

### Part 2: learner, public and guardian

| Method and path | Purpose | Notes |
| --- | --- | --- |
| `GET leaderboard/?band=&scope=&skill=` | Page 43 | `band` is `17_plus` or `under_17` and must equal the viewer's own band (otherwise 404). `scope`: city, province, pakistan, gender, skill, improved. Returns top 20 plus the viewer row and standing. |
| `GET credentials/` , `PATCH credentials/<id>/` | Own credentials; set `is_public`, `is_featured` | At most 3 featured. Only `verified` credentials. |
| `GET profile/` , `PATCH profile/` | Customiser | Writable: headline, summary, city, province, gender, goals, visibility booleans, `board_name_style`, `open_to_opportunities`. Making the profile public needs age 17 or over (or the parent switch for 13 to 16, which still shows username only). |
| `PATCH outcomes/<id>/` | `{is_public}` | |
| `GET verify/<code>/` | Public credential record | No auth. Code normalised (upper case, dashes optional). Same 404 body for malformed, unknown and not-yet-issued codes. Revoked returns status, credential name and date only. Cache 30 s. |
| `GET profiles/<username>/` | Public profile | No auth. 404 unless the owner is 17 or over, `public_profile` is true and the name style is not private. Only fields marked public. Cache 60 s. |
| `GET kids/` | Guardian's children (username, first name, mode) | For the link list on settings |
| `GET kids/<username>/` | Child space data | Guardian of that `ChildProfile` only. Greeting name, mission, resume, stickers, safety line key. |
| `POST kids/<username>/lessons/<id>/complete-stage/` | Mission step | Same rules as the learner version, for the child's enrolment |
| `POST kids/<username>/grown-up/` | `{pin}` | Checks `Family.parent_pin_hash` with `check_password`. Five wrong tries in 15 minutes lock it for 15 minutes (cache counter per user and child). Returns `{ok: true}` only; the grown-up area itself is Phase 6. |

### Throttles

Subclasses of `IdentityRateThrottle` read `getattr(settings, "LEARNING_THROTTLE_RATES", {})` with code defaults, the Phase 3A pattern: `verify` 30/minute per IP, `profiles` 60/minute per IP, `submit` 10/hour per user, `pin` handled by the counter above. Normal learner reads use the default user rate.

## Celery Tasks

`apps/learning/tasks.py`, built on `RetryableTask` like the support task.

- `run_precheck(submission_id)`: loads the submission, runs the rules in `prechecks.py`, writes `precheck`, sets `precheck_at`, moves to `in_review`, calls `notify(... topic="reviews")`. Rules: content present; original work (normalised SHA-256 differs from every other learner's submission for the same lesson); note present; basic syntax for HTML lessons (balanced tags using `html.parser`); objective questions auto-marked (not applicable). No external call. Idempotent: it does nothing unless the status is `sent`. On an unexpected error the status stays `sent`, the error is logged without the content, and the task retries up to the project limit.
- `weekly_streak_rollover()`: Monday 00:10 UTC. For each user with an alive streak, compute its length in weeks; for each milestone reached exactly this week, increment `StreakAward.times` once per run (guard `last_run_start`), create a `BadgeAward` with `source_key = streak:<user>:<milestone>:<run_start>`, and `notify(topic="progress")`. Running it twice changes nothing.

A streak is alive when the user has activity in this week or last week; its length counts consecutive active weeks back from the latest active one. A gap resets the length and the owner sees no warning (the dashboard only shows an active streak; the achievements page greys the flame for the owner).

No Elasticsearch, Stripe, Dash or other integration changes.

## Permissions & Auth

- `IsActiveLearner`: authenticated and `request.auth.get("active_role") == "learner"`. A learner with another active role (for example a parent who also learns) must switch role first; the shell offers the existing role switch.
- `IsGuardianOfChild`: object-level. The signed-in user must have a `FamilyMembership` in the child's family. Used for all `kids/` endpoints.
- Own-data rule: every learner query starts from `request.user` (`.filter(user=request.user)` or via the enrolment). No endpoint takes a user id.
- Public identity: leaderboards, credentials and profiles call `apps.rbac.policy.public_identity()`. Under-17s expose only username and avatar seed.
- Minors submitting: if the learner has a linked `ChildProfile` whose `ConsentSettings.approve_before_review` is true (the default), the submit endpoint returns 403 `guardian_approval_needed` with kind wording, because the approval screen is Phase 6. Seeded minors therefore have no submissions.
- No new RBAC permissions or groups. No feature-entitlement checks (billing is Phase 5).
- Organisation scoping: learner data is per user. `Enrolment` and friends have no organisation column; the user's `organization` is not used to read them.

## Backend Changes

Files in `apps/learning/`:

| File | Purpose |
| --- | --- |
| `apps.py`, `__init__.py`, `admin.py` | App config; admin for every model. `SubmissionAdmin.save_model` calls `finalise_scored` when status flips to scored/needs_work. `CredentialAdmin` has a revoke action (reason required). |
| `levels.py` | `LEVELS` (n, key, min_orbits, min_paths) and `level_for(orbits, finished_paths)`; `to_next(...)` returns orbits and paths still needed. Thresholds: 0, 300, 800, 1,500 + 1 path, 3,000 + 2, 5,000 + 4. `[thresholds to confirm]`. |
| `services/progress.py` | Unit ordering (level, serial, title as in the catalog serializer), unlock rule, `complete_stage`, percent maths, enrolment completion |
| `services/points.py` | `award(user, kind, amount, reason, source_key, submission=None)` using `get_or_create` on `source_key`; totals; week gain; `finalise_scored` (orbits by band: Pass 100, Merit 180, Distinction 250; credential; badge; notification; stage 4; enrolment completion; level badge when the level rises) |
| `services/streaks.py` | `record_activity`, `current_streak`, milestone logic |
| `services/credentials.py` | Code generation (retry on collision), `normalise_code`, public record builder |
| `services/leaderboard.py` | Band and scope queries, name styles, place rules, ranking, cache (60 s, key hashed from band, scope, skill, city or province) |
| `services/quota.py` | Count of this month's submissions; `LEARNING_REVIEW_QUOTA_PER_MONTH` (default 8) |
| `services/notify.py` | `notify(user, topic, title, body, link_path)`, respects `NotificationPreference` |
| `prechecks.py` | The rule list used by the task |
| `serializers.py`, `views.py`, `views_public.py`, `views_kids.py`, `urls.py`, `permissions.py`, `throttling.py` | API |
| `tasks.py`, `seed_learning.py` | As above |
| `tests/` | See Test plan |

Shared-file edits: `dep/settings/base.py` (`"apps.learning"` in INSTALLED_APPS, plus `LEARNING_REVIEW_QUOTA_PER_MONTH = 8`, `LEARNING_BOARD_MIN_CITY = 5`), `dep/urls_v1.py` (one line), `apps/core/management/commands/seed_data.py` (one registry tuple). No `.env.example` change.

Formulas used everywhere:

- Unit percent = `floor((completed_stages + stage_percent / 100) / 4 * 100)`.
- Path percent = `floor(sum of unit stage values / (4 * units) * 100)`.
- Orbits this week = ledger sum since Monday 00:00 UTC.
- Level progress percent (ring) = `(orbits - this_min) / (next_min - this_min)`; the top level is full.

### Seed content

Dates are relative to "now" so the sample always looks recent.

- **Catalog top-up (tagged `sample-learning:`):** HTML gets lessons so that it has 3 beginner and 10 intermediate units (13 lessons, including the 4 that exist), each with `description`, `goal` and `instructions`. Email HTML elective gets 6 units. A kids course (Ages 8 to 10) gets two lessons: "Make a pattern with three shapes" (15 minutes) and "Colour mixing" (4 steps). Path percent 62 for Bilal comes out of the formula: 3 beginner units done (12 stages), intermediate units 1 to 4 done (16), unit 5 with 3 stages done and its check waiting (3), unit 6 at 1 stage done and 60% of the next (1.6): 32.6 of 52, floor 62. Email HTML is seeded to 15% (3.6 of 24 stages). The spec's "Stage 1: Try it" label for Email HTML cannot be both that and 15%, so I follow the 15% from your screenshot.
- **Bilal (`bilal.a`):** `is_sample`, Lahore, Punjab, male, headline from Page 56, public profile on, board style first_initial. Ledger: 1,240 Orbits (contact form +180, first portfolio page +100, a `sample_balance` entry for the rest) and 385 Momentum. Activity for the last 4 weeks gives a 4-week streak; `StreakAward` times 6, 2, 1, 0, 0. Credentials DEP-9F2L-T4RB (contact form for a tailoring shop, Merit 82) and DEP-3RWP-K6HN (first portfolio page, Pass 71), both public and featured. Café menu page in review (attempt 1, sent 2 days ago, content and note exactly as Page 55, three flagged rubric checks). Two quick reviews due plus one more (Headings and page structure, Links and file paths, Alt text that helps). Two unread notifications. Outcomes: first paid website (confirmed), 10 community service hours (confirmed), second freelance project (being checked).
- **Hina (`hina.k`):** Retention marketer path with submissions matching Page 3 (scores 78, 91, 86, 58, one in review, one running pre-check, one waiting), criteria and feedback for Module 5, 7 reviews used this month.
- **Iqra (`iqra.n`):** credential DEP-7K3Q-M9TX (HTML Intermediate, Distinction 91, cricket club website).
- **Leaderboard adults (17 and over):** the 15 rows of Page 43. Sana R. (`sana.r`, 2,140, Lahore), Usman K. (1,985, Karachi), a private learner (1,870, Islamabad), Mehwish A. (1,760, Faisalabad), Areeba S. (1,655, Lahore, profile hidden), seven fillers from 1,590 down to 1,320 (including `iqra.n` and `hina.k`; the rest are generated `sample.learner.NN`), Daniyal F. (1,275, Multan), Bilal (1,240), a private learner (1,205, Peshawar). Page 26's alternate table (Mehwish in Islamabad) is not followed.
- **Under-17 board:** six learners aged 13 to 16 in sample families: Zara (`bluecomet27`) and Sami (`swiftriver58`) plus four generated, five in Lahore (so the city shows) and one in Karachi (province shows). `show_on_kids_board` true for all six. `bravefalcon04` stays off the board because he has no parent link.
- **Credentials for Page 18:** DEP-4H2N-Q8WD revoked (earner `hina.k`, hidden when revoked); DEP-2M7B-W5QF and DEP-5R8T-2LXC for Zara. DEP-6C4M-P2VR and DEP-7K3Q-M9XT are intentionally absent.
- **Starting check:** six HTML questions, the first as in Page 54, five drafted `[copy to confirm]`.
- **Ali (child space):** `ChildProfile` Ali gets an enrolment in the kids course, "Make a pattern" at stage 1, "Colour mixing" at step 2 of 4, three stickers (Colour mixer, First drawing, Good listener). Family FA-1032's `parent_pin_hash` is set to a hash of `2468`, announced in the seed output as a sample PIN.

## Frontend

Files in `frontend/src`. Tokens, logical CSS, existing `dep` components (`Button`, `Badge`, `Card`, `ProgressBar`, `LevelRing`, `StreakBadge`, `Avatar`, `LeaderboardRow`, kids components). No new package.

### Data layer

- `lib/learn.ts`: response types and thin functions over `authedGet/authedPost/authedPatch` (note: there is no PUT or DELETE; every write uses POST or PATCH). Public functions for `verify` and `profiles` use server `fetch` with the 30 s and 60 s revalidate and the `catalog.ts` base-URL helper.
- `lib/useApi.ts`: `useApi<T>(path)` returning `{data, error, loading, reload}`; `useAction` for writes with a pending flag and a kind error message through the existing `normalizeError`.
- `lib/levels.ts`, `lib/credentialCode.ts` (`normaliseCode`, `formatCode`, regex), `lib/ordinal.ts` (`14th`, locale aware via `Intl.PluralRules` where the language has ordinals, plain number otherwise). These are pure and unit-tested.
- `lib/routes.ts` additions: `learn`, `learnPaths`, `learnPath(slug)`, `learnLesson(id)`, `learnCheck(slug)`, `learnReview(id)`, `learnSubmissions`, `learnSubmission(id)`, `learnAchievements`, `learnLeaderboards`, `learnCredentials`, `learnProfile`, `learnNotifications`, `verifyCode(code)`, `publicProfile(username)`, `kidsSpace(username)`. `checkCredential` (`/verify`) already exists.

### Routes

Under `src/app/[locale]/`:

- `(learner)/layout.tsx` and pages: `learn/page.tsx`, `learn/paths/page.tsx`, `learn/paths/[slug]/page.tsx`, `learn/lessons/[id]/page.tsx`, `learn/check/[slug]/page.tsx`, `learn/reviews/[id]/page.tsx`, `learn/submissions/page.tsx`, `learn/submissions/[id]/page.tsx`, `learn/submissions/new/page.tsx`, `learn/achievements/page.tsx`, `learn/leaderboards/page.tsx`, `learn/credentials/page.tsx`, `learn/profile/page.tsx`, `learn/notifications/page.tsx`. All `noindex`. Pages are thin server components that render client components.
- `(public)/verify/page.tsx` (code from `?code=`), `(public)/verify/[code]/page.tsx`, `(public)/profile/[username]/page.tsx`. Server rendered, `generateMetadata` with `noindex` for minors' credentials and for non-verified results.
- `(kids)/layout.tsx` and `kids/[username]/page.tsx`: forces `data-theme="light"`, `RequireSession`, guardian check by the API's 404.

### Components

- `components/learner/shell/`: `LearnerShell` (client; `RequireSession`, role check with a kind "switch to your learner role" notice using the existing roles page), `LearnerTopBar` (logo, tabs Today and My paths, secondary links, `BellButton`, `AvatarMenu` with Profile, Settings, language switcher, sign out), `SampleBanner`, small footer "© [year] Wertec". Tabs are links with `aria-current`.
- `components/learner/dashboard/`: `Greeting`, `LevelCard`, `ResumeCard`, `UnitChecklist`, `QuickReviews`, `WaitingForVerifier`, `PathCards`, `EmptyToday`.
- `components/learner/paths/`: `PathList`, `UnitList`, `AddPathButton` (used on the skill page).
- `components/learner/lesson/`: `LessonView`, `StageTracker`, `CompleteStageButton`.
- `components/learner/check/`: `CheckFlow` (one question per screen, radio group, "I don't know yet", progress, answers kept in `sessionStorage`), `CheckResultCard`.
- `components/learner/review/`: `ReviewFlow`.
- `components/learner/submissions/`: `QuotaBar`, `StatusTabs`, `SubmissionList`, `Pipeline`, `CriteriaTable`, `FeedbackCard`, `FeedbackRating`, `PrecheckList`, `RubricChecks`, `CodeBlock` (numbered, read-only, `tabIndex=0`, labelled, React-escaped text only), `SubmitForm`.
- `components/learner/achievements/`: `RankCard`, `PointsCards`, `StreakMilestones`, `BadgeList`, `BoardSlice`.
- `components/learner/leaderboard/`: `BandTabs`, `ScopeFilters`, `StandingLine`, `BoardList`, `IdentityStyleSelect`.
- `components/learner/credentials/`: `CredentialList` (code, share link, copy button with a polite status message).
- `components/learner/profile/`: `VisibilityToggle` (a real `switch` role with a visible state word), `AboutSection`, `GoalsSection`, `FeaturedWork`, `OutcomesSection`, `SkillsSection`, `ShareLink`, `OpportunityToggle`.
- `components/learner/notifications/`: `NotificationList`.
- `components/verify/`: `CodeForm`, `RecordCard` (verified, revoked, not found), `EmployerNote`, `FourStages`, `PublicProfileView`.
- `components/kids/`: `KidsSpaceView`, `MissionCard`, `ResumeCard`, `StickerShelf`, `ReadToMe` (`speechSynthesis`, hidden if unsupported), `PinPad` (large buttons, no autofocus trap, kind errors), `SafetyLine`.
- Small edits: `components/auth/SignInForm.tsx` and `JoinForm.tsx` (landing by role through `lib/landing.ts`: learner `/learn`, others `/settings`; a safe `next` still wins), the skill page (`AddPathButton`), and `app/[locale]/(public)/settings/account/page.tsx` (child space links for guardians, from `GET kids/`).

### Styles

`styles/learner.css`, `styles/verify.css`, `styles/kids-space.css`, imported in the locale layout next to the others. Tokens only; logical properties; the momentum register (coral) only for the learner's forward step buttons, progress fills, the level ring and flames; navy elsewhere; `critical` plus icon and words for errors; kids pages use kids tokens and always light.

### Messages

New namespaces in all four locales, merged by the same script as before: `Learner` (shell, dashboard, paths, lesson, check, review, notifications), `Submissions`, `Achievements`, `Leaderboard`, `Credentials` (list and verify), `LearnerProfile`, `PublicProfile`, `KidsSpace`. Existing `Dep.levels` supplies level names. English-only content (lessons, questions, feedback) carries `lang="en"` and the "This page is in English for now" note through the existing `EnglishNote`. Codes, ranks and Orbits are wrapped in `Num` for right-to-left. Urdu mirrors automatically through logical properties. Copy follows the coaching voice; drafted strings are listed for review.

### Accessibility notes

One `h1` per page. The pipeline and the status steps are ordered lists whose current item says "Current step" in words. Tabs and filters are links or real buttons. The visibility switches announce state. The starting check is a `fieldset` with a `legend`. Tables have captions. The code block is focusable and labelled. Live regions (`role="status"`) announce saves and copy actions. Touch targets are at least 44px.

## Correctness properties

These become tests.

1. Awarding the same `source_key` twice leaves one ledger row and one total (idempotency), including a double call of `finalise_scored`.
2. No Orbit entry exists without a verified submission, except `sample_balance` rows for sample profiles.
3. A learner cannot read or change another learner's lesson, submission, review, check, credential, profile or notification (404 each).
4. Public responses (`verify`, `profiles`) never contain email, phone, date of birth, internal ids or a real name for under-17s. A revoked code reveals no earner.
5. Malformed, unknown and not-yet-issued codes return identical bodies and status.
6. Leaderboard: no under-13 appears; the two bands never mix; under-17 rows have no name and no profile link; city shows only above the minimum count, otherwise province; no location on the gender view; a private adult shows as "Private learner".
7. Level never decreases when Orbits increase; levels 4 to 6 need the paths as well.
8. A unit with fewer than 3 stages blocks the next unit; stage 4 can only be set by `finalise_scored`.
9. The monthly quota counts every attempt in the calendar month, and the next submit after the limit fails with `review_quota_reached` and creates nothing.
10. A credential code is unique, matches the format, and cannot be changed after creation.
11. `normalise_code` gives the same result for `dep-7k3q-m9tx`, `DEP7K3QM9TX` and ` DEP-7K3Q-M9TX `.
12. A guardian can open only their own children's space; a wrong PIN five times locks the PIN for 15 minutes.
13. `weekly_streak_rollover` run twice in one week creates each badge once.
14. Notifications for a switched-off topic are not created, except `safety`.

## Test plan

Named so I run only these.

- Backend (`apps/learning/tests/`): `test_levels.py`, `test_points.py` (idempotency, finalise), `test_streaks.py`, `test_quota.py`, `test_prechecks.py`, `test_progress_api.py` (dashboard, paths, lessons, unlock, stages, authz), `test_check_review_api.py`, `test_submissions_api.py` (create, quota, consent, detail, rating, authz), `test_tasks.py` (eager precheck and rollover), `test_notifications.py`, `test_credentials.py` (code, lookup, revoked, shape), `test_leaderboard.py`, `test_profile_api.py`, `test_public_profile.py`, `test_kids_api.py`, `test_seed_learning.py` (counts, idempotent, reverse, production no-op, spec numbers: Bilal 1,240 and 62%, rank 14, Page 3 numbers). Plus `apps/core/tests/test_seed_data_command.py` once.
- Frontend (vitest): `levels.test.ts`, `credentialCode.test.ts`, `ordinal.test.ts`, `landing.test.ts`, `routes` builders, and the existing `messages.test.ts` parity.
- Browser: the scripted flows from the requirements, run once per part, on a built `next start`.

## Risks and open decisions

- **Round trips from the client.** Signed-in pages load after the shell mounts; the first view shows a loading state. Accepted because the session is client-only today. A server session is a larger change and out of scope.
- **Minors cannot submit yet** (guardian approval is Phase 6). That is deliberate and says so kindly in the UI.
- **`seed_people._Context` is private.** If importing it is awkward, I will pass the needed values (password, organisation) through a small public wrapper in `seed_learning.py`, not by editing `seed_people`.
- **Level thresholds, review turnaround, drafted questions and lesson text** are placeholders and are listed in the report.
- **Weeks start Monday 00:00 UTC**, not Pakistan time. A learner active late on Sunday evening local time counts for the next week. Fine for sample data; revisit before launch.
- **Spec conflicts** follow the defaults you approved (1,240 Orbits, Café in review, Hina as the Page 3 sample, Email HTML at 15%). The public profile shows 2 verified pieces, not the spec's 3.
- **Hook interception** on writes outside `.kiro` may need identical resends; I verify each file after writing.

## As built (Part 1)

Deviations from the design above, recorded when Part 1 was finished.

- **`Enrolment.target_level`** (migration `0003_enrolment_target_level`). A path's units are the course lessons up to the target level, so Bilal's HTML path (aimed at intermediate) has 13 units and the percent formula gives the 62% on the supplied screenshot. Counting the advanced lesson would give 58%.
- **`GET learn/shell/`** returns `name`, `is_sample` and `unread` for the top bar. It was not in the design.
- **Resume lesson** skips units that already have three stages done (waiting for a verifier), so Bilal's resume lands on "Tables that make sense".
- **Quick review rule:** at least two thirds right moves the interval to the next of 3, 7, 14, 30 days; otherwise it resets to 3. Momentum +5 once per day.
- **Orbits by band:** Pass 100, Merit 180, Distinction 250. Bands: pass 70 to 79, merit 80 to 89, distinction 90 and over. Level thresholds 0, 300, 800, 1500 plus one path, 3000 plus two, 5000 plus four, all `[thresholds to confirm]`.
- **Celery task names** are `learning.tasks.run_precheck` and `learning.tasks.weekly_streak_rollover` (the autodiscovered names), not `apps.learning...`. The periodic-task migration uses the same name.
- **Message namespaces** are `Learner` (shell and common) plus `LearnerToday`, `LearnerPaths`, `LearnerLesson`, `LearnerCheck`, `LearnerReview`, `LearnerSubmissions`, `LearnerAchievements`, `LearnerNotifications`, not the three namespaces named in the Frontend section.
- **Ordinals** use ICU `selectordinal` in messages, so there is no `lib/ordinal.ts`.
- **Landing:** `lib/landing.ts` sends learners to `/learn` and everyone else to `/settings`; `SignInForm` and `JoinForm` use it when there is no safe `next`.
- **Signed-out visitors** on `/learn/*` see the shared `RequireSession` prompt, whose copy is the Settings one ("Sign in to see and change your settings"). A learner-specific line needs a catalogue key in four locales and is left for a later pass.
- **Seed:** Café menu page is In review; codes DEP-6C4M-P2VR and DEP-7K3Q-M9XT are absent (the lookup says not found). Hina reproduces Page 3 (7 of 8 reviews used; scores 78, 91, 86, 58). The seed is reversible with `reverse_learning`.
- **Session race (fixed):** on a full page load the page's data call and the session provider both asked for a token at once. The refresh cookie is single-use, so the second call failed and the page showed the sign-in prompt, about one load in three. lib/auth.ts now shares one in-flight refresh (lib/auth.test.ts). This predates 3B but only showed once pages fetched on mount.

## As built (Part 2)

- **Backend files:** `services/leaderboard.py`, `names.py`, `profile.py`, `kids.py`; `views_board.py`, `views_profile.py`, `views_public.py`, `views_kids.py`; `seed_board.py` (seed for the board, Page 18 credentials and Ali); `tests/conftest.py` clears the cache around every test (boards, throttles and PIN counters live there).
- **Leaderboard:** 15 learners on the 17 and over board, so Bilal is 14th of 15 (Page 43's "14th place" is the only figure the spec gives). Under-17 board has 6 learners. `board_slice` in the achievements payload is the viewer plus one row either side.
- **Profile:** `board_name_style` values are `first_initial`, `initials`, `private` (the model's list). Teens aged 13 to 16 can set `public_profile` with the parent switch, but `profiles/<username>/` still answers 404 for anyone under 17 in this phase. The public profile has no streak (no visibility flag exists for it).
- **Kids:** the resume lesson in `kids/<username>/` can be `locked: true` because the earlier lesson has fewer than 3 stages; the page ignores `locked` on the resume card. A PIN needs 4 to 12 digits; five wrong tries in 15 minutes lock it (429 `pin_locked`). The grown-up area itself is Phase 6.
- **Frontend namespaces:** `LearnerLeaderboard`, `LearnerCredentials`, `LearnerProfile`, `Verify`, `PublicProfile`, `KidsSpace`, plus `LearnerAchievements.board` and a shared `Provinces`. Public profile components live in `components/publicprofile/` (not `components/verify/`) so the two page groups do not share a folder. Stylesheets: `learner-leaderboard.css`, `learner-credentials.css`, `learner-profile.css`, `verify.css`, `public-profile.css`, `kids-space.css`.
- **Public pages:** `/verify/[code]` redirects to the canonical code when the segment differs only by case or dashes; an unreadable code shows the same not-found card as an unknown one. Both public pages and the child space are `noindex`.
- **Small shared edits:** `lib/auth.ts` (single in-flight refresh), `components/dep/LeaderboardRow.tsx` (name wrapped in `<bdi>` so a trailing full stop stays in place in right-to-left), `components/settings/AccountPanel.tsx` (one `KidsSpaceLinks` line).
- **Public cache:** the browser may keep a `verify` or `profiles` response for up to 60 seconds, so a visibility change can take that long to show on the public page.
