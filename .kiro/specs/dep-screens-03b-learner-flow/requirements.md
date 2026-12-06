# Requirements: DEP Screens, Phase 3B: Learner flow

**Spec ID:** dep-screens-03b-learner-flow (branch `dev`, no ticket ID)
**Date:** 2026-10-29
**Status:** Draft

## Summary

Phase 3B builds the signed-in learner experience from #[[file:docs/dep_screen_specifications.md]]: the learner dashboard (Page 3 and the screenshot you supplied), starting check (54), daily workspace (25), submission detail (55), achievements (26), leaderboards (43), credential check (18), shared credential view (42), public profile customiser (56), verified public profile (57) and the child learning space (31).

Today the platform has no learner data at all. There is no enrolment, lesson progress, submission, review, Orbits, level, streak, badge, credential, leaderboard, in-app notification or learner profile (city, province, gender). There is also no signed-in area: no learner app shell, no dashboard route (sign-in lands on `/settings`), and server components cannot see the session. This phase adds a new `apps/learning` backend app for all of it, a seed of sample learners built on the Phase 3A catalog, and a learner area in the frontend.

The phase is large (11 screens, about 15 new models). It is written as one spec in two parts so you approve once and I build in two batches, committing between them:

- **Part 1, the learning loop:** learner shell, dashboard, My paths, starting check, lesson page, quick reviews, submissions list and detail, achievements, notifications.
- **Part 2, trust and public:** leaderboards, credential check and shared credential view, profile customiser, public profile, child learning space.

## Affected Services

- **Backend:** new app `apps/learning` (models, API, Celery tasks, seed, admin). Shared-file edits limited to `dep/settings/base.py` (INSTALLED_APPS, throttle and Celery beat settings), `dep/urls_v1.py` (one `learn/` line) and `.env.example` if a new variable is needed. No change to `apps/identity` or `apps/catalog` models.
- **Frontend:** new `(learner)` route group, public routes `/verify`, `/verify/[code]` and `/profile/[username]`, a kids route, new components, messages in four languages. Small edits to the Phase 2 sign-in and join forms (landing route) and `routes.ts`.
- **Celery:** pre-check task and weekly streak task.
- **No Elasticsearch, Stripe or Dash change.**

## Findings that shape this spec

- `CourseModule` is the lesson and is shared by many courses. The seeded HTML, Email marketing and Assessment and marking skills have 4, 4 and 6 lessons with only title, level and minutes (no instructions or content). Page 25 says HTML Intermediate has 10 units; the seed has 4 HTML lessons in total.
- `Course.badge_id` and `certificate_id` are bare UUIDs with no target tables.
- Under-17s are derived from `date_of_birth`. A child with no login exists only as a `ChildProfile` (Ali has none; he is 8). Under-13s "learn inside a parent's family account", so Page 31 cannot be a child signing in on their own.
- `apps/rbac/policy.public_identity()` already returns the safe public identity (username, avatar seed, no name) for under-17s. I will reuse it for leaderboards, credentials and profiles.
- `NotificationPreference` already has topics `progress, reviews, billing, safety, community` (safety always on). In-app notifications must respect it.
- Sample users that exist: `bilal.a`, `iqra.n`, `hina.k`, `sana.r`, `bravefalcon04` (13 to 16), `bluecomet27` (Zara, 14), `swiftriver58` (Sami, 15), Ali (8, no login).

## Spec contradictions and how I will treat them

| Contradiction | Default I will follow |
| --- | --- |
| Orbits for Bilal: 1,240 (Pages 25, 43, your screenshot) vs 1,440 (Pages 26, 56, 57) | 1,240, with 260 to Practitioner (threshold 1,500). All screens read the same total. |
| Café menu page: "In review" (Pages 25, 55, screenshot) vs verified Merit 84% with code DEP-6C4M-P2VR (Pages 26, 56, 57, 18) | In review, because your screenshot shows it. Code DEP-6C4M-P2VR is reserved but not issued, so the lookup says "not found yet". Pages 56 and 57 feature his two verified items (contact form for a tailoring shop, first portfolio page). |
| Page 3 is a Retention Marketer path with a monthly review quota; the screenshot and Page 25 are HTML | The Submissions screen is generic. Bilal's seed is HTML. Hina's seed reproduces Page 3 (Retention marketer, 7 of 8 reviews used, scores 78, 91, 86, 58) so every Page 3 state is visible. |
| Leaderboard called "Monthly" (title) and "boards reset weekly" (rules) | Ranked by total verified Orbits, titled by month. "Most improved" ranks Orbits gained in the last 30 days. No weekly reset. |
| Page 43 shows ranks 1 to 15 | Seed 15 adult sample learners so Bilal is 14th, as the page shows. |
| Page 18 lists under-17 learner "SwiftComet27"; the seed has `bluecomet27` | Use Zara's account; her codes show `BlueComet27`. Same rule, different name. |
| Page 11 hours (13.5 vs 14) | Already settled in 3A. |
| Level thresholds beyond Practitioner (1,500 Orbits plus one finished path) are not in the spec | Starter 0, Learner 300, Builder 800, Practitioner 1,500 plus 1 path, Specialist 3,000 plus 2 paths, Industry Ready 5,000 plus 4 paths. Held in one config, marked `[thresholds to confirm]`. |

## User Stories

- As a learner, I want one calm page that shows where I left off, what is next and what is waiting for a verifier, so that I can keep going without searching.
- As a learner, I want a short starting check where "I don't know yet" is fine, so that my pace is set without anyone skipping the basics.
- As a learner, I want to see my submissions, scores, criteria and feedback, and the stages each one passes through, so that I know what to improve.
- As a learner, I want Orbits, levels, streaks and badges that only reward verified work and steady practice, so that progress feels earned.
- As a learner, I want to see a leaderboard I can trust and choose how my name appears, so that competition stays friendly and private.
- As a learner, I want to share a verified credential link and a public profile I control, so that employers and clients can check my work.
- As an employer or anyone else, I want to enter a credential code and see whether it is real, so that I can trust it without an account.
- As a parent, I want my young child to have a simple, safe learning space that I unlock, so that they can do a mission without chat or public exposure.
- As a learner under 17, I want my real name and photo never shown publicly, so that I stay safe.

## Acceptance Criteria

### Foundation (Part 1)

- [ ] **Learner area.** A `(learner)` route group with its own layout and shell (top bar with "Today" and "My paths" tabs as in your screenshot, a bell with unread count, an avatar menu, and the sub-pages listed below). It is `noindex`, wrapped in `RequireSession`, and shows a kind sign-in prompt when signed out. The public header and footer are untouched.
- [ ] **Landing after sign-in.** A signed-in learner lands on `/learn` (Today). A parent keeps `/settings` for now. The sign-in and join forms choose the landing route from the active role; a safe `next` still wins.
- [ ] **Sample banner.** Seeded learners see "Signed in as Bilal (Sample), adult learner. Everything here is Sample data." Real users never see it.
- [ ] **Sub-navigation.** Today, My paths, Submissions, Credentials, Achievements, Leaderboards. A "Plan and billing" tab is not shown until Phase 5. Profile is in the avatar menu.
- [ ] **Notifications.** A minimal in-app notification list with unread count, mark one or all read, and links. Kinds respect `NotificationPreference` topics; `safety` cannot be switched off. The bell on every learner screen shows the count (2 for Bilal in the seed).

### Part 1: Dashboard (Page 3, Page 25 and screenshot) at `/learn`

- [ ] Greeting "Good to see you again, Bilal." with a lead sentence, in the coaching voice.
- [ ] Level card: `LevelRing` with level number and name, "1,240 Orbits. 260 more to reach Practitioner, plus one whole path finished.", the current streak badge ("4-week streak"), and a link "See my achievements".
- [ ] "Pick up where you left off" card: skill, level, "Unit 6 of 10", lesson title, "Stage 2 of 4: Understand it", a 40% bar, a momentum button "Continue lesson" and a link "See the whole path".
- [ ] "This unit" checklist with the four stages (Try it, Understand it, Make something real, Get it checked) marked Done, You are here or Next. States are told apart by words and icons, not colour.
- [ ] "Quick reviews due today": up to three rows (title, how long ago, number of questions) each with a Review button.
- [ ] "Waiting for a verifier": the project, "In review", the sent date, "[timescale to confirm]"; below it the latest verified result ("Verified last week: ... Merit (82%). +180 Orbits.") with "See it".
- [ ] "Your paths": cards for each enrolled path with percent complete (HTML 62%, Email HTML elective 15%).
- [ ] Empty states for a new learner: no path yet gives one clear next step to Explore or the starting check, never a blank page.

### Part 1: My paths, lesson page and quick reviews

- [ ] **My paths** `/learn/paths` lists enrolled paths with progress and an "Add a path" link to Explore. Starting a path from a Phase 3A skill page creates an enrolment (the "Start my free trial" button on available skills continues to join or sign in; an "Add this path" action appears for signed-in learners).
- [ ] **Path detail** `/learn/paths/[slug]` ("See the whole path"): units in order with the learner's stage in each, minutes, and which are locked. No unit is skipped: units unlock in order.
- [ ] **Lesson page** `/learn/lessons/[id]` (new, not in the spec; needed so "Continue lesson" works): lesson title, minutes, goal, instructions, the four-stage tracker, and a "I've done this stage" action that advances the stage, awards Momentum points and updates the streak. Reached only for a lesson in the learner's own enrolment. Stage 3 links to submitting; stage 4 is completed only by a verified review.
- [ ] **Quick review** `/learn/reviews/[id]`: a short set of multiple-choice questions, auto-marked, "I don't know yet" accepted and never penalised. Completing it awards Momentum points and schedules the next review. Sample content for three review sets (headings and page structure, links and file paths, alt text that helps).

### Part 1: Starting check (Page 54) at `/learn/check/[slug]`

- [ ] Six questions, one at a time, with progress ("Question 1 of 6"). The option "I don't know yet" is always present and is not penalised.
- [ ] Rules are shown plainly: it sets pace and practice density only, nobody skips a unit, results are private to the learner.
- [ ] Finishing stores a pacing result (for example `steady`, `standard`, `quick`) used for suggested minutes per week. It never removes or reorders units.
- [ ] Offered once when a path is added; the learner can retake it. Question 1 is exactly the spec sample; the other five are drafted sample questions marked `[copy to confirm]`.
- [ ] Keyboard and screen reader friendly: radio group semantics, visible focus, answers kept if the page reloads.

### Part 1: Submissions (Page 3) at `/learn/submissions`

- [ ] "Monthly review quota": "7 of 8 reviews used this month (Resubmissions count. Resets on [first of next month])." The limit comes from one setting (default 8) and is enforced when submitting.
- [ ] Filter tabs with counts: All, In progress, Needs work, Scored.
- [ ] Average score across scored submissions with the passing mark (70/100).
- [ ] For the selected submission: the stage pipeline (Submitted, AI pre-check, In review, Feedback, Scored) with dates, score, the criteria breakdown (for example Segment logic 4 / 5), reviewer feedback text, reviewer description (role and years in field, "top-rated"; no personal name), and a 1 to 5 "Was this feedback useful?" rating the learner can set once and change.
- [ ] List of submissions with project name, module, and status (Scored with score, Needs work with score, In review, AI pre-check running, Waiting for pre-check).
- [ ] The AI pre-check list (files attached, original work, brief questions answered, objective questions auto-marked) shown as ticks with words.
- [ ] "Needs work" is positive wording, shown only to the learner; never public.
- [ ] **Submit for review** (new, needed so the flow works): a form with a note and pasted code or text (no file upload in this phase). It checks the monthly quota, creates a submission in "Sent", and starts a Celery pre-check. The pre-check is rule-based, not an AI call: required content present, not empty, and basic HTML parses. It moves the submission to "In review". Scoring is done by an expert in Phase 8; until then only seeded submissions are scored (an admin can score in Django admin for testing).

### Part 1: Submission detail (Page 55) at `/learn/submissions/[id]`

- [ ] Project name, attempt number, sent date, current state, and the four-step status (Sent, Pre-check, With your verifier, Feedback ready) with the current step announced in words.
- [ ] The learner's code in a numbered, read-only, keyboard-focusable block (`index.html` sample), plus the learner's note to the verifier.
- [ ] Rubric checks as a list with state words (Not yet checked, Needs a look, Passed). In the seed, the flagged items are the spec's three (`h2` to `h4`, `alt="image"`, "Click here"). Flags show only to the learner and verifier, wording kind and specific.
- [ ] A learner can open only their own submissions; another user's id returns 404.

### Part 1: Achievements (Page 26) at `/learn/achievements`

- [ ] Rank card: level N of 6 with name, Orbits to next, `LevelRing`.
- [ ] Orbits (only from verified work, 100 to 250 per module, "+N this week") and Momentum points (separate, sustains streaks, never on boards), each with a plain explanation.
- [ ] Streak milestones: 1-week, 4-week, 12-week, 6-month, 1-year with times achieved ("Not yet" when none), active streak highlighted. A broken streak never shows a warning and never shows publicly.
- [ ] Recent milestone badges: verified module badges (+Orbits), streak badges, level badges.
- [ ] A small leaderboard slice with the learner's own row (`you`), linking to the full board.
- [ ] Level rules: levels 1 to 3 on Orbits alone; 4 to 6 also need whole paths finished.

### Part 2: Leaderboards (Page 43) at `/learn/leaderboards`

- [ ] Age band tabs: 17 and over, Under 17. Strictly separate; a learner sees only their own band.
- [ ] Scope filters: My city, My province, Pakistan, Gender, Skill (HTML), Most improved.
- [ ] Rows use `LeaderboardRow`: rank, avatar, name, level, place, Orbits, streak flame, and a profile link only when allowed (Available / Hidden / Active). The learner's own row is shown even outside the top rows, and the page states their standing ("14th place in 17 and over").
- [ ] Identity options each learner can set: first name and initial, initials only, or fully private ("Private learner"). Default for new adults: first name and initial. Under-17s: system username and shape avatar only, no profile link.
- [ ] Under-17 rules: city shows only when at least a minimum number of learners from that city are on the board (config, default 5), otherwise the province; no location at all on a Gender view; kids with `show_on_kids_board` off are not listed; under-13s never appear on any public board.
- [ ] Orbits only from verified work; broken streaks never shown. The data comes from one cached query (60 s).

### Part 2: Credentials

- [ ] **Credential check (Page 18) at `/verify`:** an input for `DEP-XXXX-XXXX` (any case, with or without dashes), a "Check this code" button, results in the spec's format (Status, Credential, Earner with grade, Verified artifact, Verifier, Code) and clear states: Verified, Revoked (shown plainly with the date), Not found ("We couldn't find that code. Check each character and try again."). No sign-in. The employer callout from the spec is shown.
- [ ] **Shared credential view (Page 42) at `/verify/[code]`:** the full public record with earner, skill and level, grade band (Pass, Merit, Distinction) and percent, project artifact, evaluator description, code, the four completed stages, and the employer reassurance note. This is the link a learner shares. Pages are `noindex` for under-17 records.
- [ ] **Learner credentials list** `/learn/credentials` (Page 3's Credentials tab): all issued credentials with code, share link and a copy action.
- [ ] Codes are random, unique, immutable and issued only when a submission is verified with a passing score. A revoked credential stays on record with a reason and date; revoking is done in Django admin in this phase.
- [ ] Under-17 earners appear as their system username (for example `BlueComet27`), never a real name, photo or city.
- [ ] Anonymous lookups are rate-limited and always return the same shape for "not found", so codes cannot be guessed by brute force. Responses are cacheable for a short time and never expose email, phone, date of birth or internal ids.
- [ ] Sample codes from the spec are seeded: DEP-7K3Q-M9TX (Iqra N., Distinction 91%), DEP-9F2L-T4RB and DEP-3RWP-K6HN (Bilal A.), DEP-2M7B-W5QF and DEP-5R8T-2LXC (BlueComet27, under 17), DEP-4H2N-Q8WD (revoked). DEP-6C4M-P2VR and DEP-7K3Q-M9XT return "not found".

### Part 2: Profile customiser and public profile

- [ ] **Customiser (Page 56) at `/learn/profile`:** About you (name, city, headline) Public or Only me; Goals (Only me by default); Profile share link; Verified work to feature (choose up to 3 of the learner's verified credentials, each with its code and a Public or Only me toggle); Verified real-world outcomes (read-only list with a visibility toggle; a seeded first paid website and 10 community service hours); Skills in progress (Only me by default); Opportunities status toggle ("Open to opportunities") that shows a badge without revealing phone or email.
- [ ] Every toggle is a real labelled control with its current state announced. Changes save when made and confirm kindly.
- [ ] A "Preview what people see" link opens the public view.
- [ ] **Public profile (Page 57) at `/profile/[username]`:** name, city, headline, "Open to opportunities", count of verified pieces, level and Orbits, summary statement, featured credentials with codes linking to the verification view, confirmed outcomes, skills in progress when public, and a code lookup box. Only fields set to Public appear. A profile that is not public, does not exist, or belongs to an under-17 returns the same 404.
- [ ] Only adults (17 and over) can make a profile public in this phase. Learners aged 13 to 16 need a parent switch (`ConsentSettings.public_profile`) and are shown by username only; this is checked in the API, not just the UI. Under-13s have no public profile at all.
- [ ] The share link is `/profile/<username>`. Usernames come from the existing `UserHandle`.

### Part 2: Child learning space (Page 31)

- [ ] **Where it lives:** `/kids/[username]` for a child profile (Ali, `BraveOtter08`). It opens only for a signed-in guardian of that child, in the kids' theme (always light, `KidsPanel`, `KidsCard`, `KidsSticker`), with large type and no chat. Under-13s do not sign in on their own.
- [ ] Greeting "Hi Ali! Ready for today's mission? It's a fun one.", a mission card (title, prompt, about 15 minutes, `Read to me`, `Start my mission`), a resume card ("Colour mixing, Step 2 of 4. You're doing great.", `Continue`), a sticker collection (Colour mixer, First drawing, Good listener), and the safety line "There's no chat on DEP. Your grown-up sees your work first and helps you hand it in."
- [ ] `Read to me` uses the browser's speech synthesis when available and is hidden when it is not. No audio files and no third-party service.
- [ ] `Grown-up area` is protected by the family PIN. The PIN pad checks against the existing `Family.parent_pin_hash`; wrong attempts are limited and kindly worded. Setting the PIN is Phase 6; the seed sets a sample PIN for FA-1032 and says so.
- [ ] Mission and sticker progress is stored for the child and visible to the parent only (`badges_and_progress_private_to_parent`). The child never appears on any public board, credential or profile page.
- [ ] Teacher tasks ("From Ms Farah") are Phase 7. The section is not shown until tasks exist.
- [ ] Entry point until Phase 6: a link "Open Ali's learning space" for each child on the parent's `/settings/account` page.

### Cross-cutting

- [ ] **Authorisation:** every learner endpoint requires sign-in and the learner role (or guardian role for `/kids`). A learner can read and change only their own data. Tests include a second learner trying another learner's lesson, submission, review, credential list and profile settings.
- [ ] **Privacy:** public endpoints return only fields marked public. Minors are masked with `public_identity()`. Orbit totals and levels are public only through leaderboards and profiles the learner has made visible.
- [ ] **Money and idempotency:** Orbits and Momentum points are written to a ledger with a unique source key so one verified submission can award Orbits once, even if the task runs twice. No Orbit is created without a verified submission.
- [ ] **Celery:** the pre-check and the weekly streak rollover run as tasks. The rollover is idempotent and records milestone badges once.
- [ ] **Seed:** Bilal (Level 3, 1,240 Orbits, 4-week streak, HTML 62%, Email HTML 15%, Café in review, two verified credentials, 2 notifications), Hina (Retention marketer, Page 3 data), Iqra (Distinction credential), 15 adult leaderboard learners with city, province, gender and Orbits, the under-17 board learners (Zara, Sami, bravefalcon04 with a consent toggle), Ali's mission and stickers, the three quick-review sets, the six HTML check questions, and richer text for the HTML lessons. All tagged as sample, no-op in production, reversible by removing only seeded rows. Registry order: after `catalog` and `people`.
- [ ] **Design system:** tokens only, logical CSS properties, the momentum register (coral) for the learner's own forward steps and progress, navy for everything else, `critical` for errors with words and an icon, no gradients, no emoji, visible focus, targets of at least 44px, light and dark themes, kids theme always light.
- [ ] **Languages:** all new UI strings in English, Urdu (mirrored), French and German with catalogue parity. Lesson text, question text and feedback written in English show "This page is in English for now" in other languages. Numbers and codes in Urdu sit in `dir="ltr"`.
- [ ] **Voice:** coaching voice, British English, no em or en dashes, sentence case, buttons are verbs. Copy for new pages is drafted by me and listed for your review.
- [ ] **Accessibility:** one `h1` per page, labelled landmarks, progress and status announced in words, tabs and filters are real controls, tables have captions.
- [ ] **Quality gates:** `tsc`, vitest, `npm run build`, `makemigrations --check`, the named backend tests, screenshots in light, dark, English, Urdu, desktop and 360px mobile, and a scripted browser run of the main flows (add a path, starting check, complete a stage, submit, view detail, credential lookup, change a visibility toggle).

## Scope

### In Scope

- Everything in the acceptance criteria above, in two parts.
- New app `apps/learning` with its migration, admin, API, tasks and seed.
- Route `/verify` (planned in `routes.ts`) and the new routes listed above.
- Small supporting screens that the spec implies but does not draw: path detail, lesson page, quick review, submit form, notifications list, credentials list. Each is deliberately minimal.

### Out of Scope

- Expert review queue, scoring tools, calibration, standards (Phase 8). A real reviewer scores submissions there; here scoring is seeded or done in admin.
- AI draft feedback or AI pre-check calls. The pre-check is rule-based.
- File upload for submissions (code or text paste only).
- Plan and billing tab, trial status, checkout (Phase 5).
- Family dashboard, child detail, setting the family PIN, consents UI, teacher access (Phase 6). Teacher tasks and class work for Page 31 (Phase 7).
- Community, mentorship, outcome ledger, service projects (Phase 10). Outcomes here are a small read-only list with a visibility toggle.
- Admin screens for revoking credentials and reviewing content (Phase 9). Django admin is enough for now.
- Signed-in state on the public header (known gap from Phase 2; I will list it as a follow-up).
- Native-speaker review of Urdu, French and German (listed in the report).
- Real-time updates, push notifications or email for in-app notifications.

## Open Questions (I will take the default if you say "yes")

1. **One spec in two parts, or split into two specs?** Default: one spec, one approval, two build batches with a commit between them. Alternative: approve and build Part 1 now, write Part 2's spec later.
2. **Where do the new models live?** Default: a new app `apps/learning` and nothing added to `apps/identity` or `apps/catalog`. City, province, gender, headline, visibility and sample flag go in a one-to-one `LearnerProfile` there.
3. **Child progress.** A child without a login has no `User`. Default: progress records can belong to a `User` or a `ChildProfile` (exactly one), so kids' missions and stickers do not need a fake account.
4. **Levels and thresholds.** Default: the table in "Spec contradictions", in one config, flagged `[thresholds to confirm]`.
5. **Contradictions.** Default: as in the table (1,240 Orbits, Café in review, Hina as the Page 3 sample, 15 leaderboard learners, no weekly reset).
6. **Minimal extras.** Default: yes to the lesson page, quick review page, submit form with a rule-based pre-check, notifications and credentials list, because the screens' buttons would otherwise lead nowhere. Say no to any you would rather skip.
7. **Public profile age rule.** Default: adults only in this phase; 13 to 16 need parent consent and show username only; under-13 none.
8. **Quota default.** Default: 8 reviews a month for every learner (a setting), because Phase 5 will tie it to plans.
9. **Landing.** Default: learners land on `/learn`, parents stay on `/settings`, other roles stay on `/settings` until their phase.
10. **Child access.** Default: guardians open `/kids/[username]` (link on their settings page) and the family PIN guards the grown-up area, as described. Alternative: wait for Phase 6 and skip Page 31 here.

## Dependencies

- Phase 1 shell, tokens, components and catalogue test; Phase 2 identity, roles, family models, sign-in and settings; Phase 3A catalog (courses, lessons, skill pages).
- Existing: Celery and Redis, `apps.rbac.policy.public_identity`, `IdentityRateThrottle`, `NotificationPreference`, `ConsentSettings`, `Family.parent_pin_hash`, `seed_people` helpers.
- No external services. No new pip or npm packages are expected.
- Placeholders that stay open: `[timescale to confirm]` for review turnaround, `[thresholds to confirm]` for levels, `[copy to confirm]` for drafted questions and lesson text.

## References

- Screen spec: #[[file:docs/dep_screen_specifications.md]] (Pages 3, 18, 25, 26, 31, 42, 43, 54, 55, 56, 57)
- Handoff and rules: #[[file:docs/dep-screens-handoff.md]]
- Design system: #[[file:.kiro/steering/DEP_Front_end_Design_System_and_checklist.md]]
- Phase 3A as built: #[[file:.kiro/specs/dep-screens-03a-public-catalog/design.md]]
- Phase 2 as built: #[[file:.kiro/specs/dep-screens-02-identity-roles/design.md]]
- Catalog models: #[[file:apps/catalog/models.py]]
- Family models: #[[file:apps/identity/models_family.py]]
- Session and API client: #[[file:frontend/src/lib/auth.ts]]
- Seed registry: #[[file:apps/core/management/commands/seed_data.py]]
- Dashboard screenshot: supplied in chat (top bar Today / My paths, level card, "Pick up where you left off", quick reviews, waiting for a verifier, your paths)
