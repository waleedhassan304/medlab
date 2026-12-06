# Tasks: DEP Screens, Phase 3A: Public site, Explore and catalog

**Spec ID:** dep-screens-03a-public-catalog
**Date:** 2026-10-29
**Status:** Complete

Requirements: #[[file:.kiro/specs/dep-screens-03a-public-catalog/requirements.md]]
Design: #[[file:.kiro/specs/dep-screens-03a-public-catalog/design.md]]

Shorthand (repo root unless `<FE>`):
- `<T>` = `docker compose exec -T web pytest --ds=dep.settings.testing`. Add `--create-db` after any migration change. One pytest session at a time (shared test database). Redirect output to a file in `$env:TEMP` and read it.
- `<M>` = `docker compose exec -T web python manage.py`
- `<FE>` = run inside `frontend/`
- Requirement tags: **Catalog**, **Support**, **Seed**, **Screens**, **Gates**.

Constraints for every task and every sub-agent prompt:
- Run only the tests named in a task. No whole-suite run.
- Migrations are generated with `makemigrations`, read before applying, never hand-written or edited once applied.
- Approved edits to shared files, and only these: `dep/settings/base.py` (two lines: `"apps.support"` in `INSTALLED_APPS`, `SUPPORT_EMAIL`), `dep/urls_v1.py` (one `support/` line). Do not touch anything else in `dep/settings/*`, `Dockerfile`, `docker-compose*.yml`, `docker/nginx/*`, or applied migrations.
- Use `django.utils.timezone.now()`, `.objects` (soft-delete aware), the existing flat error helpers in `apps/identity/api_errors.py`, and the `{data, meta, errors}` envelope for catalog and help reads.
- Backup first: `pg_dump -Fc` of the dev database into `$env:TEMP` (never into the repo) before any `migrate`.
- Frontend: tokens only, logical CSS properties, British English, coaching voice, no em or en dashes, no emoji, no gradients, catalogue parity for en, ur, fr, de. `generateMetadata` uses `getTranslations("Namespace")` without a locale argument.
- Each page: one `h1`, labelled landmarks, visible focus, 44px targets, state never by colour alone.
- Read before writing: how server code reaches the API (`frontend/next.config.ts`, env name for the backend URL), how `forms.css` is imported, and the signature of `normalise_phone` and the email queue helper in `apps/identity/services/`. Note the answers in the task.

## Pre-Implementation

- [x] Requirements approved (with sample ranks, rating and verified count seeded; testimonials not built)
- [x] Design approved, including the two settings lines and the one URL line
- [x] Dev database backup taken (task 4.1)

## Execution batches

| Batch | Tasks | Mode | Why |
| --- | --- | --- | --- |
| A | 1 | Sequential | Models and migration |
| B | 2, 3 | Sequential | API on top of models; support app is separate files but shares the test database |
| C | 4 | Sequential | Seeds, then migrate and seed the dev database |
| D | 5 | Sequential | Frontend foundations and the English catalogue |
| E | 6.1 to 6.6 | Parallel, one agent per group (files do not overlap) | Pages read only the catalogue and `lib/catalog.ts` |
| F | 7 | `ur`, `fr`, `de` in parallel after E | Independent files, keys are settled |
| G | 8, 9 | Sequential | Verification, then docs |
| H | 10 | Sequential | Per-file commits |

After each batch run `get_diagnostics` on touched files and the named tests.

## 1. Catalog models and migration

- [x] 1.1 `apps/catalog/models.py`
  - `Course`: add `kind`, `slug`, `skill_area`, `availability`, `demand_rank`, `rating`, `verified_count`, `parent` (self FK, `related_name="children"`), `translations` (JSON, default `dict`), with choices exactly as in the design, and a partial unique constraint on `(kind, slug)` where `slug != ""`.
  - `CourseModule`: add `level` (choices) and `estimated_minutes`.
  - Existing fields and constraints unchanged. Choice lists live as module-level constants.
  - _Requirements: Catalog_
- [x] 1.2 `<M> makemigrations catalog`, then read the file
  - Expect only `AddField` and `AddConstraint`; no data operations; defaults on every new column. Do not apply yet.
  - _Requirements: Catalog, Gates_
- [x] 1.3 `apps/catalog/admin.py`: register `Course` and `CourseModule` (list display, filters on `kind`, `availability`, `skill_area`, search on slug)
  - _Requirements: Catalog_

## 2. Catalog API

- [x] 2.1 `apps/catalog/language.py`
  - `ALLOWED_LANGUAGES = ("en", "ur", "fr", "de")`, `resolve_language(request)` (query `lang`, then first `Accept-Language` tag, else `en`; anything not on the list becomes `en`), `pick(translations, lang, key)` returning the value and the language served.
  - _Requirements: Catalog_
- [x] 2.2 `apps/catalog/throttling.py` and `pagination.py` (As built: `pagination.py` skipped, the LimitOffset-style envelope lives in `views.py`)
  - Throttle: scope `catalog_read`, rate from `getattr(settings, "CATALOG_THROTTLE_RATES", {"catalog_read": "120/minute"})`, same style as `apps/identity/throttling.py`. Flat 429 via `FlatThrottleMixin`.
  - Pagination: limit and offset (default 24, max 100) returning the envelope with `meta.count`, `limit`, `offset`.
  - _Requirements: Catalog_
- [x] 2.3 `apps/catalog/filters.py`
  - A parameter serializer validating `kind`, `skill_area`, `level`, `availability`, `q` (2 to 100 characters, else 400 `query_too_short`), `ordering` (`rank` or `title`), `lang`.
  - `public_courses()` returns `Course.objects.filter(status="published").exclude(kind="")`. `apply_filters()` applies filters and `q` as `icontains` over `translations__<lang>__title`, `__summary` and the English ones, with the language already validated.
  - `facets(qs, params)` returns `groups`, `areas`, `availability` using the counting rule in the design (each ignores its own filter). Default order: available first, `-demand_rank` nulls last, English title.
  - _Requirements: Catalog_
- [x] 2.4 `apps/catalog/serializers.py`, `views.py`, `urls.py`
  - `CatalogItemListView` and `CatalogItemDetailView` with `AllowAny`, `authentication_classes = []`, the throttle, the 60 second cache keyed by sorted query string plus language, and response shapes from the design. Detail adds `headline`, `context`, `prerequisites`, `levels`, `lessons` (ordered by level then `serial_number`), `children`, `body_language`.
  - Routes: `items/` and `items/<kind>/<slug>/` under the existing `catalog/` mount. Unknown or hidden item gives the envelope 404.
  - _Requirements: Catalog_
- [x] 2.5 Tests `apps/catalog/tests/test_public_api.py`
  - Cases: anonymous access works; an expired bearer token does not cause 401; hidden items (draft, deleted, empty `kind`) never appear in list, search or detail; filters; `q` under 2 characters gives 400; language fallback and `language_served`; counts follow the counting rule; envelope shape; 404 shape.
  - Hypothesis properties from the design: visibility, language, counts, search safety (including `%`, `_`, quotes, emoji, Urdu).
  - Run `<T> --create-db apps/catalog/tests/test_public_api.py`; apply the migration to the test database through `--create-db` only.
  - _Requirements: Catalog, Gates_

## 3. Support app (contact and help)

- [x] 3.1 Create `apps/support` (`__init__.py`, `apps.py`, `models.py`, `admin.py`)
  - `ContactMessage` and `HelpArticle` as in the design, on `BaseModel`. Admin: `ContactMessage` read-only, `HelpArticle` editable with filters.
  - _Requirements: Support_
- [x] 3.2 Approved shared-file edits
  - `dep/settings/base.py`: add `"apps.support"` to `INSTALLED_APPS` and `SUPPORT_EMAIL = get_env("SUPPORT_EMAIL", "", required=False)`. `dep/urls_v1.py`: add `path("support/", include("apps.support.urls"))`. `.env.example`: add `SUPPORT_EMAIL=`. Show the diff of each shared file and confirm it is exactly these lines.
  - _Requirements: Support, Gates_
- [x] 3.3 `<M> makemigrations support`, then read `0001_initial.py`
  - Only `CreateModel` operations. Do not apply yet. Then `<M> makemigrations --check --dry-run` is clean.
  - _Requirements: Support, Gates_
- [x] 3.4 `apps/support/serializers.py`, `views.py`, `urls.py`, `throttling.py`
  - Help list and detail with the filters and `meta.categories` from the design (reuse the catalog language helper and pagination style; cap at 100).
  - `ContactCreateView`: validate category, message 10 to 4000, name 1 to 120, `contact` email or mobile (via `normalise_phone`); create the row with a unique `DEP-XXXXXXXX` reference; return the flat 201 `{detail, code: "contact_received", reference}`; throttles 5 per hour per IP and 3 per hour per contact address with the flat `throttled` error; `authentication_classes = []`.
  - _Requirements: Support_
- [x] 3.5 `apps/support/tasks.py`: `send_contact_emails(message_id)`
  - Queue on commit, in-process when `IDENTITY_EMAIL_ASYNC` is false (follow `apps/identity/tasks.py`). Staff notice to `SUPPORT_EMAIL` (skipped with a warning when empty). Acknowledgement to the sender in their language with English fallback. Exceptions caught and logged without the message text.
  - _Requirements: Support_
- [x] 3.6 Tests `apps/support/tests/test_contact.py` and `test_help_api.py`
  - Contact: 201 and reference format; stored fields; mobile normalised; bad category, short message, no contact all give 400; identical response body for an email with an account and one without; throttle gives the flat `throttled` error; email task sends the acknowledgement and survives a mail error (use the locmem backend). Help: published only, filters, category counts, detail 404 for drafts, language fallback.
  - Run `<T> --create-db apps/support`.
  - _Requirements: Support, Gates_

## 4. Seeds, migrate, dev database

- [x] 4.1 Backup and apply migrations
  - `pg_dump -Fc` of the dev database to `$env:TEMP\dep_backup_phase3a.dump`; report the size. Then `<M> migrate`; `<M> makemigrations --check --dry-run` exits 0; `<M> showmigrations catalog support` shows all applied.
  - _Requirements: Catalog, Support, Gates_
- [x] 4.2 `apps/catalog/seed_catalog.py`
  - `seed_catalog(apps, schema_editor)` and `reverse_catalog`, by `(kind, slug)` with `update_or_create`, items and counts as in the design (8 skills with the named ranks, rating and verified count, 6 careers with children via `parent`, 4 business, 2 paths, 2 world, 2 education, 3 kids with age bands). Lessons: 6 for Assessment and marking (2, 3, 2.5, 2.5, 1.5, 2 hours), 4 each for HTML and Email marketing, linked through `modules`. English long text in the coaching voice, no invented testimonials. Titles and summaries in `en`, `ur`, `fr`, `de`. Reverse removes only the seeded slugs.
  - _Requirements: Seed_
- [x] 4.3 `apps/support/seed_help.py`
  - About 16 articles (the six learner questions and four walkthroughs from Page 52, plus a few for parents, teachers, experts, organisations, account). English bodies as lists of paragraphs; titles and summaries in four languages. `seed_help` and `reverse_help`.
  - _Requirements: Seed_
- [x] 4.4 `apps/core/management/commands/seed_data.py`: add two registry tuples (`catalog`, `help`) before the `people` entry
  - _Requirements: Seed_
- [x] 4.5 Tests `apps/catalog/tests/test_seed_catalog.py` and `apps/support/tests/test_seed_help.py`
  - Seeds run twice give identical counts; hidden or foreign rows untouched; reverse removes only seeded slugs; the Page 1 ranks and the Page 11 rating and count are present; every seeded item has an English title and all four languages for title and summary.
  - Run `<T> apps/catalog/tests/test_seed_catalog.py apps/support/tests/test_seed_help.py apps/core/tests/test_seed_data_command.py`.
  - _Requirements: Seed, Gates_
- [x] 4.6 `<M> seed_data` against the dev database, then `curl.exe` smoke checks through nginx
  - `/api/v1/catalog/items/` (count and `meta`), `/api/v1/catalog/items/skill/html/`, `/api/v1/catalog/items/?q=email&lang=ur`, `/api/v1/support/help/articles/?top=1`, and a `POST /api/v1/support/contact/` from a file body. Restart `web`, `celery-worker` and `celery-beat` first. Report the status codes.
  - _Requirements: Seed, Gates_

## 5. Frontend foundations

- [x] 5.1 `lib/routes.ts`: add `explorePaths`, `exploreWorld`, `exploreEducation`, and builders `exploreItem(routeKind, slug)` and `helpArticle(slug)`; move nothing else
  - _Requirements: Screens_
- [x] 5.2 `lib/catalog.ts`
  - Types, `ROUTE_KIND` map, `listCatalog`, `getCatalogItem`, `listHelp`, `getHelpArticle` using server `fetch` with `next: { revalidate: 60 }` and the page locale as `lang`; envelope parsing; a thrown error on failure. Small vitest for the query-string builder and the route-to-kind map.
  - _Requirements: Screens_
- [x] 5.3 `styles/explore.css` and `styles/content.css`, imported next to `forms.css`
  - Tokens only, logical properties. Classes for: explore header, tabs, chips, area list, ranked table, item row, level table, context grid, curriculum list, prerequisite buttons, help layouts, home sections, prose, age matrix, legal tabs.
  - _Requirements: Screens_
- [x] 5.4 Shared components `components/content/` (`PageHero`, `Prose`, `AgeMatrix`, `EnglishNote`) and `components/explore/` (`ExploreHeader`, `ExploreTabs`, `FilterChips`, `ItemRow`, `EmptyResults`) (As built: `Prose`, `AgeMatrix` and `ExploreHeader` skipped; `SearchForm`, `useLabels` and `Num` added)
  - Badges: `soon` for coming soon, `neutral` for available now, `free` for kids; never `verified`. Numbers formatted with `Intl.NumberFormat(locale)` and wrapped in `dir="ltr"` spans.
  - _Requirements: Screens_
- [x] 5.5 English catalogue: `Home`, `Explore`, `Skill`, `Search`, `Help`, `Contact`, `About`, `Safeguarding`, `Legal`, `ExpertCode`, `CatalogLabels` in `messages/en.json`
  - Text comes from Pages 1, 2, 11, 20 to 24, 52, 53 in the coaching voice. Typographic apostrophe. `[to confirm]` and `[text to confirm with adviser]` placeholders for the support email, WhatsApp number, hours, emergency number and full legal text. `Home.pricing.amount` holds "Rs 5,000". No dashes.
  - Merge with a small script in `$env:TEMP` (as in Phase 2), not by hand. Keys are final after this task; later tasks may not add keys without telling me.
  - _Requirements: Screens_

## 6. Pages (batch E, parallel agents; each gets its screen spec text, the catalogue keys, the design section and the constraints)

- [x] 6.1 Home (2): `(public)/page.tsx` and `components/home/*`
  - Hero with search (form to `/search`), quick suggestions, three doors to the join pages, four-step framework, audience selector, 13-and-over proposition, first steps, credential proof, pricing hook, FAQ.
- [x] 6.2 Explore (1): `explore/page.tsx`, `explore/[kind]/page.tsx`, `components/explore/{AreaList,RankedTable}`
  - Filters from `searchParams`; tab counts from `meta.groups`; skills view with area list and ranked table; empty state; unknown `[kind]` gives `notFound()`.
- [x] 6.3 Skill detail (11): `explore/[kind]/[slug]/page.tsx` and `components/skill/*`
  - Includes the client `PrereqChecklist` (device storage, `aria-pressed`, live count). Coming-soon items point to `/contact?topic=<slug>`.
- [x] 6.4 Search (53) and Help (52): `search/page.tsx`, `help/page.tsx`, `help/[slug]/page.tsx`, `components/help/*`
- [x] 6.5 Contact (22): `contact/page.tsx`, `components/contact/ContactForm.tsx`
  - Client form using the existing `post` helper and error mapping; success shows the reference; pre-fills `topic` from the query.
- [x] 6.6 Static pages: `about`, `safeguarding`, `expert-code-of-conduct`, `legal/page.tsx` (redirect), `legal/[tab]/page.tsx`
  - Plain-English summary first on Safeguarding and Legal; age matrix; five gates; parental controls; escalation steps; code-of-conduct sections; `EnglishNote` for the other three languages where text is English only.
- [x] 6.7 After the batch: `get_diagnostics` on every new file, then `<FE> npx tsc --noEmit`. Fix integration problems myself; do not re-dispatch for small fixes.

## 7. Translations (batch F, three parallel agents)

- [x] 7.1 `messages/ur.json`: all new namespaces; Urdu in a plain register, brand and numerals handled, placeholders unchanged
- [x] 7.2 `messages/fr.json`: all new namespaces
- [x] 7.3 `messages/de.json`: all new namespaces, gender-neutral role nouns
  - Each agent returns a list of phrases it is unsure about, for the native-review note. The catalogue parity test must pass.

## 8. Verification

- [x] 8.1 `<FE> npx tsc --noEmit`, `npx vitest run`, `npm run build` pass; all new routes prerender or render in four locales
- [x] 8.2 Static checks: no physical-direction CSS, no Google font hosts, no gradients, no emoji, no em or en dashes in `messages` and `src`; token parity script clean
- [x] 8.3 `next start` on its own port against the Docker backend; headless Chrome screenshots of Home, Explore, Explore skills, a skill detail, Search, Help, Contact, Safeguarding and Legal in English and Urdu, light and dark, mobile and desktop. View each screenshot.
- [x] 8.4 Browser run (script outside the repo, paced under the nginx limits): search "email" and open a result; filter by availability; prerequisites buttons keep their state after reload; contact form shows a reference; unknown `/explore/xyz` gives 404; a signed-in user sees the same pages with the account header. Stop `next start` afterwards.
- [x] 8.5 `get_diagnostics` on every new and edited file, backend and frontend; `<M> makemigrations --check --dry-run` exits 0

## 9. Docs and close-out

- [x] 9.1 `docs/seed-data.md`: catalog and help sections, the sample-content note, the 60 second cache note, `make seed-data` reminder
- [x] 9.2 Tick every task, set the status line, add an "As built" section to `design.md` for each deviation
- [x] 9.3 Ask you: update steering files? Convert patterns into skills?

## 10. Commit (one commit per file)

- [x] 10.1 List every changed and new path under `apps/catalog`, `apps/support`, `apps/core/management/commands/seed_data.py`, `dep/settings/base.py`, `dep/urls_v1.py`, `.env.example`, `docs/seed-data.md`, `frontend/src`, `frontend/messages`, `.kiro/specs/dep-screens-03a-public-catalog/`. Do not stage `.next`, `node_modules`, build output, `__pycache__`, dumps, `.kiro/steering/DEP_Front_end_Design_System_and_checklist.md`, `docs/dep_screen_specifications.md` or the `catalog-course-module-models` spec edits.
- [x] 10.2 Commit each file alone with its own conventional message that names what changed in that file (for example `feat(catalog): add public item list and detail views`, `chore(catalog): add migration for course kind, slug and translations`, `feat(frontend): add skill prerequisites checklist`), in dependency order: models and migrations, backend code, tests, seeds, settings and URLs, docs, frontend lib, styles, components, pages, messages, specs. Run the loop in the foreground, one file at a time, and stop on the first failure.
- [x] 10.3 Verify: one file per commit, `git status` shows only the excluded files, and the final tree matches the working tree before the first commit. Do not push.

## Follow-ups (not part of this phase)

- Phase 3B: learner flow (3, 54, 25, 55, 26, 43, 18, 42, 56, 57, 31), built on this catalog.
- A skill listed under more than one career (many-to-many).
- The "Group" chips under a skill area on Page 1.
- Cache invalidation on content edits.
- Pricing page and real plan data replace `Home.pricing.amount` (Phase 5).
- Replace `[to confirm]` placeholders when the support email, WhatsApp number, hours, emergency number and legal text are known.
