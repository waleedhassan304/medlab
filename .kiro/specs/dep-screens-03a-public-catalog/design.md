# Design: DEP Screens, Phase 3A: Public site, Explore and catalog

**Spec ID:** dep-screens-03a-public-catalog
**Date:** 2026-10-29
**Status:** Draft

Requirements: #[[file:.kiro/specs/dep-screens-03a-public-catalog/requirements.md]]

## Overview

Two backend changes feed ten public screens.

1. `apps/catalog` gets extra columns on `Course` and `CourseModule`, one public read endpoint (list, search, counts) and one detail endpoint. All catalog text lives in a `translations` JSON column on `Course`.
2. A new small app `apps/support` stores contact messages and Help Centre articles and exposes three public endpoints.

The frontend renders everything on the server (React server components), reads the backend with a cached `fetch`, and keeps filters in the URL, so filter chips, tabs and search are plain links and work without client JavaScript. Only two pieces are client components: the prerequisites checklist (device storage) and the contact form.

Decisions and why:

| Decision | Alternative | Why this one |
| --- | --- | --- |
| `kind`, `slug`, `translations` and friends on `Course` | New Skill, Career, Level tables | Approved earlier; the screens are one list with a type, so one table is enough for 3A. |
| One list endpoint returns the items plus counts in `meta` | Separate `/facets` and `/search` endpoints | One query path, one cache entry, no drift between the list and its counts. |
| Offset-style pagination wrapped in the existing `{data, meta, errors}` envelope | The repo's cursor pagination | Cursor pagination cannot give a count, and Explore needs counts. |
| Server-side `fetch` with `revalidate: 60` | Client fetching | Fast first paint, crawlable, and it keeps the server address out of the browser. |
| New app `apps/support` | Put contact and help into `apps/catalog` or `apps/identity` | Different job and different lifecycle. Costs one extra line in settings and in the URL list. |
| `icontains` search on JSON keys | pg_trgm or full-text | A few hundred rows at most. Add an index only when the table grows. |

## Database Changes

All migrations are generated with `makemigrations`, read before applying, and applied after a `pg_dump` backup of the dev database. Existing rows keep working: new columns have defaults and old rows have `kind = ""`, so they stay out of every public query.

### `apps/catalog/models.py` (`Course`)

| Field | Type | Notes |
| --- | --- | --- |
| `kind` | CharField(20), choices, default `""` | `skill`, `career`, `business`, `learning_path`, `understand_world`, `education`, `kids` |
| `slug` | SlugField(100), default `""` | Unique together with `kind` when not empty (partial unique constraint) |
| `skill_area` | CharField(30), choices, default `""` | `self_development`, `people_skills`, `physical_skills`, `tech`, `creative`, `business`, `ecommerce`, `marketing`, `health_care`, `law_public_service`, `kids` |
| `availability` | CharField(15), choices, default `coming_soon` | `available`, `coming_soon` |
| `demand_rank` | PositiveSmallIntegerField, null | 0 to 100 |
| `rating` | DecimalField(2,1), null | 0.0 to 5.0 |
| `verified_count` | PositiveIntegerField, null | |
| `parent` | FK to self, null, SET_NULL, `related_name="children"` | "Belongs under". A skill points at the career or path it is listed under. One parent only in 3A (a skill in two careers is a later change). |
| `translations` | JSONField, default `dict` | Shape below |

Visibility rule: an item is public when `status == "published"`, `kind != ""` and it is not soft-deleted. The existing free-text `status` column is reused so no extra flag is needed.

`translations` shape (English is required, other languages are optional and hold only what is translated):

```json
{
  "en": {
    "title": "Assessment and marking",
    "summary": "Mark fairly, and give feedback that helps every pupil improve.",
    "headline": "...",
    "context": { "i_am_a": ["Trainee teacher"], "what_changes": "...", "where_leads": "...", "how_seen": "..." },
    "prerequisites": ["Mark schemes for your subject", "..."],
    "levels": { "beginner": {"capability": "...", "output": "30 marked scripts"}, "intermediate": {}, "advanced": {} }
  },
  "ur": { "title": "...", "summary": "..." }
}
```

### `apps/catalog/models.py` (`CourseModule`)

| Field | Type | Notes |
| --- | --- | --- |
| `level` | CharField(15), choices, default `""` | `beginner`, `intermediate`, `advanced` |
| `estimated_minutes` | PositiveSmallIntegerField, null | Lesson length; hours are derived on screen |

Lessons of a skill are its `modules` (existing many-to-many). Lesson text is English only: title in `module_title`, summary in `description`.

### `apps/support` (new app, `BaseModel` base)

`ContactMessage`: `reference` (unique, `DEP-` plus 8 characters), `category` (`learning`, `parent`, `scholarships`, `expert`, `organisations`, `other`), `message` (max 4000), `name` (max 120), `email` (blank), `mobile` (blank, normalised), `language`, `topic` (skill slug, blank), `status` (`new`, `answered`).

`HelpArticle`: `slug` (unique), `category` (`learners`, `parents`, `teachers`, `experts`, `organisations`, `account`), `topic` (blank; e.g. `free-trial`), `is_walkthrough`, `is_top_question`, `position`, `status` (`published`, `draft`), `translations` (JSON: `{"en": {"title", "summary", "body": ["paragraph", ...]}, "ur": {"title", "summary"}}`).

Migrations: `catalog` one new file; `support` one `0001_initial`.

### Seed catalog (`apps/catalog/seed_catalog.py`)

Idempotent by `(kind, slug)`. All rows have `status="published"`. Marked as sample content in `docs/seed-data.md`.

| Group | Items |
| --- | --- |
| Skills (8) | HTML (available), Email marketing (84, available), Email campaign management with Klaviyo (88, available), Email automation flows (82), Retention marketing (80, available), Lifecycle marketing (76), SMS marketing (74, available), Assessment and marking (4.7 rating, 1,240 verified, available) |
| Careers (6) | Web developer, Front-end developer, Teacher, Digital marketer, Graphic designer, Customer support officer. Skills point at them through `parent`. |
| Business (4) | Start a bakery, Online clothing shop, Home tutoring, Freelance design |
| Learning paths (2) | Junior web developer, Digital marketing |
| Understand the world (2) | Money basics, How the internet works |
| Education (2) | Class 9 mathematics, FSc computer science |
| Kids (3) | Ages 5 to 7, Ages 8 to 10, Ages 11 to 13 (with `min_age` and `max_age`) |

Most items are `coming_soon`; those marked above are `available`. Lessons: 6 for Assessment and marking (2, 3, 2.5, 2.5, 1.5, 2 hours), 4 each for HTML and Email marketing. Titles and summaries carry `en`, `ur`, `fr` and `de`; long text is `en` only. Sample figures are the demand ranks, rating and verified count named in the requirements.

### Seed help (`apps/support/seed_help.py`)

About 16 articles: the six learner questions, four walkthroughs, and a few for parents, teachers, experts, organisations and account. English bodies in the coaching voice; titles and summaries in four languages.

Both seeds are added to `SEED_REGISTRY` in `apps/core/management/commands/seed_data.py` (two tuples) and use the same `seed_*` and `reverse_*` function pair as `seed_people`. Reverse removes only the seeded slugs.

## API Changes

All new endpoints are under `/api/v1/`, are `GET` or one `POST`, use `AllowAny` and `authentication_classes = []` (a stale token must not turn a public page into a 401), and are throttled per address. Throttle rates are read from `getattr(settings, "CATALOG_THROTTLE_RATES", {...})` with defaults in code, so `dep/settings/base.py` needs no rate lines.

### `GET /catalog/items/` (`CatalogItemListView`)

Query parameters, each validated against its allowed values (unknown value gives 400 in the standard envelope with a `code`):

| Parameter | Values |
| --- | --- |
| `kind` | the seven kinds |
| `skill_area` | the eleven areas |
| `level` | `beginner`, `intermediate`, `advanced` (items that have a lesson at that level) |
| `availability` | `available`, `coming_soon` |
| `q` | text, 2 to 100 characters. Shorter gives 400 `query_too_short`. |
| `ordering` | `rank` (default: available first, then `-demand_rank` with nulls last, then English title) or `title` |
| `limit`, `offset` | default 24, max 100 |
| `lang` | `en`, `ur`, `fr`, `de`. Falls back to the first `Accept-Language` tag, then `en`. Anything else is treated as `en`. |

The language code is checked against the allow-list before it is used as a JSON key in the query. It is never interpolated from raw input.

Response:

```json
{
  "data": [ { "kind": "skill", "slug": "html", "title": "...", "summary": "...", "language_served": "en",
              "skill_area": "tech", "availability": "available", "demand_rank": 84, "rating": null,
              "verified_count": null, "min_age": null, "max_age": null, "parent": {"kind": "career", "slug": "web-developer", "title": "Web developer"} } ],
  "meta": { "count": 30, "limit": 24, "offset": 0,
            "groups": {"skill": 8, "career": 6},
            "areas": {"tech": 9, "marketing": 6},
            "availability": {"available": 7, "coming_soon": 23},
            "language": "ur" },
  "errors": null
}
```

Counting rule: `groups` ignores the `kind` filter, `areas` ignores `skill_area`, `availability` ignores `availability`; all three respect the other filters and `q`. That gives the numbers each tab or chip would show if clicked. Three aggregate queries on the same base queryset, no extra tables.

Cache: `django.core.cache` key from the sorted query string and language, 60 seconds. No invalidation on save (edits show within a minute); a note goes in `docs/seed-data.md`.

### `GET /catalog/items/<kind>/<slug>/` (`CatalogItemDetailView`)

Adds `headline`, `context`, `prerequisites`, `levels`, `lessons` (`level`, `title`, `summary`, `minutes`, ordered by level then `serial_number`), `children` (brief items under this career or path) and `body_language` (always `en` in 3A). Unknown or hidden item gives 404 in the envelope. Same cache and throttle.

### `GET /support/help/articles/`

Filters `category`, `topic`, `walkthrough=1`, `top=1`, `q`, `lang`. Returns up to 100 articles without bodies, plus `meta.categories` (counts ignoring the category filter) and `meta.count`.

### `GET /support/help/articles/<slug>/`

Returns the article with its body paragraphs. 404 if unknown or draft.

### `POST /support/contact/` (`ContactCreateView`)

Body: `category`, `message`, `name`, `contact` (email or mobile), `language`, optional `topic`. A serializer validates: category in the list, message 10 to 4000 characters, name 1 to 120, `contact` is a valid email or a Pakistani mobile number (reusing `normalise_phone` from `apps/identity/services/identifiers.py`). Returns 201 with the flat body `{"detail": "...", "code": "contact_received", "reference": "DEP-XXXXXXXX"}`, the same style as the organisation-interest endpoint. The response never says whether the address belongs to an account. Throttle: 5 per hour per IP plus 3 per hour per contact address (cache counter), both returning the flat `throttled` error.

## Celery Tasks

`apps/support/tasks.py`: `send_contact_emails(message_id)`, queued on commit, run in-process when the existing `IDENTITY_EMAIL_ASYNC` flag is false.
- Staff notice to `settings.SUPPORT_EMAIL`. When it is empty the notice is skipped and a warning is logged (the real address is still `[to confirm]`).
- Acknowledgement to the sender when `email` is set, in their language (four short templates in the task module, English fallback), quoting the reference.
- Exceptions are caught and logged without the message text; the stored row stays `new` either way.

No other task. Catalog reads need none.

## Elasticsearch Changes

None. The existing Vertex recommender is auth-only and costs an embedding call; it is not used for public search.

## Integration Changes

Email only, through Django's configured backend. No payment, SMS or WhatsApp work. The WhatsApp number is shown as a placeholder link text only.

## Permissions & Auth

- Every new endpoint is public. No organisation scoping applies (catalog and help are platform content).
- Nothing public exposes users, orders or any child data. Kids items are plain catalog entries with an age band.
- Soft-delete: catalog and help queries use `.objects`.
- Admin: `Course`, `CourseModule`, `HelpArticle` and `ContactMessage` are registered in Django admin (`apps/catalog/admin.py` is currently a stub). Contact messages are read-only there. This is the only content editor in 3A.
- Contact messages hold personal data. Retention is not decided; the Legal page says `[text to confirm with adviser]` and this is listed under open decisions.

## Backend Changes

New files:
- `apps/catalog`: `serializers.py`, `views.py`, `urls.py` (replaces the empty list), `filters.py` (parameter validation and the faceted queryset), `pagination.py` (envelope with count), `throttling.py`, `language.py` (allow-list and fallback), `seed_catalog.py`, `tests/`.
- `apps/support`: `apps.py`, `models.py`, `serializers.py`, `views.py`, `urls.py`, `tasks.py`, `admin.py`, `seed_help.py`, `tests/`, migration.

Edits to existing files (all small and additive):
- `apps/catalog/models.py`, `apps/catalog/admin.py`.
- `apps/core/management/commands/seed_data.py`: two registry tuples.
- `dep/urls_v1.py`: one `path("support/", include("apps.support.urls"))` line.
- `dep/settings/base.py`: **two lines only**: `"apps.support"` in `INSTALLED_APPS`, and `SUPPORT_EMAIL = get_env("SUPPORT_EMAIL", "", required=False)`. This file affects every service, so these two lines need your approval with this design.
- `.env.example`: `SUPPORT_EMAIL=`.
- `docs/seed-data.md`: catalog and help sections, sample-content note, cache note.

## Frontend

Files live in `frontend/src`. Everything uses the Phase 1 tokens and components (`Card`, `Badge`, `Button`), logical CSS properties, and the public layout.

### Data layer

`lib/catalog.ts`: typed `listCatalog`, `getCatalogItem`, `listHelp`, `getHelpArticle` using `fetch(`${API_URL}/api/v1/...`, { next: { revalidate: 60 } })` with the page locale as `lang`. Route-to-kind map: `skills` to `skill`, `careers` to `career`, `business` to `business`, `paths` to `learning_path`, `world` to `understand_world`, `education` to `education`, `kids` to `kids`. A fetch failure throws and the public error page shows. `lib/auth.ts` and the session code are not touched.

### Routes (under `app/[locale]/(public)/`)

| Route | File | Notes |
| --- | --- | --- |
| `/` | `page.tsx` (replaced) | Home (2) |
| `/explore` | `explore/page.tsx` | All kinds, filters from the URL |
| `/explore/[kind]` | `explore/[kind]/page.tsx` | Any kind in the map, else 404. `skills` shows the area list and the ranked table. |
| `/explore/[kind]/[slug]` | `explore/[kind]/[slug]/page.tsx` | Detail (11) |
| `/search` | `search/page.tsx` | Page 53 |
| `/help`, `/help/[slug]` | `help/...` | Page 52 and articles |
| `/contact` | `contact/page.tsx` | Page 22 |
| `/about`, `/safeguarding`, `/expert-code-of-conduct` | one file each | Pages 20, 21, 24 |
| `/legal`, `/legal/[tab]` | `legal/...` | `/legal` redirects to `/legal/privacy`; tabs `privacy`, `terms`, `cookies`, `refunds` |

`lib/routes.ts` gains `explorePaths`, `exploreWorld`, `exploreEducation` and small builders `exploreItem(routeKind, slug)` and `helpArticle(slug)`; existing keys stay.

### Components

- `components/explore/`: `ExploreHeader` (banner and search form), `ExploreTabs` (links with `aria-current`), `FilterChips` (links), `AreaList`, `RankedTable`, `ItemRow`, `EmptyResults`.
- `components/skill/`: `PrereqChecklist` (client; "I have it" and "Not yet" buttons with `aria-pressed`, stored in `localStorage` per item, live "2 of 4 ready" text), `LevelTable`, `ContextGrid`, `Curriculum`, `VerificationSteps` (the four steps are method text in the catalogue, the same for every skill).
- `components/help/`: `HelpSearch`, `TopicChips`, `CategoryList`, `ArticleList`.
- `components/contact/ContactForm.tsx` (client; posts with the existing `post` helper, reuses `TextField` and the error mapping; success state shows the reference).
- `components/home/`: one component per Home section.
- `components/content/`: `PageHero`, `Prose`, `AgeMatrix`, `EnglishNote` (shown when the served language differs from the page language, or for English-only pages in the other three languages).

Styles: `styles/explore.css` (explore, search, skill, help) and `styles/content.css` (home sections, static pages, legal), imported where `forms.css` is imported.

### Rules applied to every screen

- Badges: "Coming soon" uses the `soon` tone; "Available now" uses `neutral`; kids items use `free`. The `verified` tone is never used on catalog items because it means proof.
- Rating and "people verified" appear as words and numbers formatted with `Intl.NumberFormat(locale)`, only when present.
- Numbers and slugs inside Urdu text sit in `dir="ltr"` spans.
- Tables have a caption and `scope` headers; tabs and chips are real links.
- Pricing text ("Rs 5,000") is one catalogue key (`Home.pricing.amount`) so Phase 5 swaps it in one place.
- `generateMetadata` on each page uses `getTranslations("Namespace")` without a locale argument (the Phase 2 lesson).
- Support email, WhatsApp number, hours, emergency number and full legal text are catalogue values written as `[to confirm]` and `[text to confirm with adviser]`, identical in all four languages.

### Catalogue

New namespaces in `en`, `ur`, `fr`, `de`: `Home`, `Explore`, `Skill`, `Search`, `Help`, `Contact`, `About`, `Safeguarding`, `Legal`, `ExpertCode`, `CatalogLabels` (kinds, areas, levels, availability, help categories). English first, then `ur`, `fr`, `de` in parallel, then the parity test. Chrome, summaries and matrices are translated; catalog and help bodies and the full legal text are English with the note.

## Correctness properties

Tested with the repo's existing `hypothesis` setup where the input space is large.

1. **Visibility:** no list, search or detail response ever contains a soft-deleted, unpublished or `kind=""` item.
2. **Language:** for any item and any language string, `language_served` is that language (when its title exists) or `en`; `title` is never empty when `en` exists; an unknown `lang` behaves as `en` and cannot reach the query as a key.
3. **Counts:** with no `kind` filter, the sum of `groups` equals `count`; the sum of `availability` equals `count`; each `areas` value never exceeds `count`.
4. **Search safety:** any text of 2 to 100 characters (including `%`, `_`, quotes, backslashes, emoji, Urdu) returns 200, never 500.
5. **Seed:** running the catalog and help seeds twice leaves identical row counts; reverse removes only seeded slugs.
6. **Contact:** the response body is identical for an email that has an account and one that does not; over the throttle limit the response is the flat `throttled` error.

## Risks and open decisions

1. **Approval needed:** two additive lines in `dep/settings/base.py` and one in `dep/urls_v1.py`, as listed above.
2. **Throttle behind the Next server:** server-side fetches share one source address. The 60-second cache means only a few calls per minute reach the API, and the default catalog rate is generous (120 per minute). If it ever bites, the Next server passes the visitor address through.
3. **No cache invalidation:** content edits appear within a minute. Acceptable for 3A.
4. **One parent per skill:** a skill listed under two careers needs a later change to a many-to-many.
5. **Dropped detail:** the "Group" chips under a skill area on Page 1 (for example "Email, SMS and retention") would need one more field and are left out.
6. **Contact message retention** is undecided and shown as a legal placeholder.
7. **nginx auth limit** (10 per minute) does not apply to these routes; they use the general API zone.

## As built

Deviations and decisions made during implementation.

- **Pagination:** no `pagination.py`. The LimitOffset-style envelope (`data` plus `meta` with `count`, `offset`, `limit`, `groups`, `areas`, `availability`) is built in `apps/catalog/views.py`.
- **Components:** `Prose` and `AgeMatrix` were not needed and were skipped. `ExploreHeader` was replaced by `PageHero`. Added `SearchForm`, `useLabels` and `Num`.
- **Footer logo:** `components/shell/SiteFooter.tsx` (Phase 1) gained the DEP logo, because the supplied Home design shows it there.
- **Home layout:** follows the supplied screenshot: centred hero, a momentum-colour first door, a green fourth step, interactive audience tabs (panels rendered on the server, `hidden` toggled) and a dark learner card. The seven non-learner audience panels use drafted copy, marked `[copy to confirm]` in the report. The price `Rs 5,000` is set once in `Home.pricing.amount`.
- **Catalog badges:** `soon` for coming soon, `neutral` for available, `free` for kids. `verified` appears only on the labelled example credential on Home.
- **ItemRow:** the area label is hidden when it equals the kind label (for example "Business Business").
- **LevelTable:** wrapped in a focusable, labelled scroll region with a minimum table width so it scrolls instead of squeezing on a 360px screen.
- **Cache keys:** hashed (SHA-1 of the validated parameters) after a test showed raw search text in keys.
- **Throttles:** read `CATALOG_THROTTLE_RATES` and `SUPPORT_THROTTLE_RATES` from settings with code defaults (120 per minute for the catalog, 5 per hour for contact). The contact form also limits each address to 3 per hour through the cache. Nginx separately limits `/api/*/auth/*` to 10 per minute per IP.
- **Seed numbers:** 29 catalog items (8 available, 21 coming soon), 14 lessons, 16 help articles. The screen spec lists Assessment and marking as 14 hours but its lessons total 13.5 hours (810 minutes); the seed follows the lessons.
- **Tests:** catalog API 35, support contact and help 37, seed tests plus `seed_data` command tests 22, `catalog.test.ts` 7, message parity 13. Browser run (headless Chrome) confirmed: prerequisite choices survive a reload, audience tabs move with the arrow key, an unknown item gives the 404 page, and the contact form returns a `DEP-XXXXXXXX` reference.
