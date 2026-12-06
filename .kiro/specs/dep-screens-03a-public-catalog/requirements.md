# Requirements: DEP Screens, Phase 3A: Public site, Explore and catalog

**Spec ID:** dep-screens-03a-public-catalog
**Date:** 2026-10-29
**Status:** Draft

## Summary

Build the public half of Phase 3: the Home page (2), Explore (1), skill detail (11), global search (53), Help Centre (52), Contact (22), About (20), Safeguarding (21), Legal (23) and the Expert Code of Conduct (24). Explore, search and skill detail are backed by a real catalog read API on `Course` and `CourseModule` with translated content and a seed catalog. Contact and Help Centre are stored in the database. Everything works without signing in. The learner flow (dashboard, starting check, workspace, submissions, achievements, credentials, profiles, leaderboards, child UI) is Phase 3B, a separate spec that starts after 3A is approved and built, because it needs the catalog this phase creates.

Assumptions taken from your "yes to all":
- Catalog shape: add `kind`, `slug` and a `translations` JSON field to `Course`, and a `level` to `CourseModule`. No new Skill or Career tables.
- English has full content. Urdu, French and German have titles and summaries only; other text falls back to English and says so.
- Safeguarding report (Page 16) and pricing (Page 10) are not in this phase.

## Affected Services

- Backend: `apps/catalog` (models, migration, public API, seed), a support area for contact messages and help articles (placement decided in design), `apps/core` seed registry.
- Frontend: new public routes, catalogue namespaces in `en`, `ur`, `fr`, `de`, route list.
- Infrastructure: none. Existing nginx limits stay as they are.

## User Stories

- As a visitor, I want to browse and search what I can learn, become or build without an account, so that I can decide whether DEP is for me.
- As a visitor, I want to open a skill and see what I would be able to do at each level, what I need first and how it is checked, so that I know what I am signing up for.
- As a learner or parent, I want a Help Centre and a contact form in a language I read, so that I can get an answer from a real person.
- As a parent, I want to read exactly how children are protected at each age, so that I can trust the platform before I add my child.
- As an expert, I want to read the Code of Conduct before I apply, so that I know what is expected.
- As a content admin, I want catalog content to live in the database and not in the code, so that adding a skill needs no release.

## Acceptance Criteria

### Catalog and seed (backend)
- [ ] `Course` gains `kind` (skill, career, business, learning_path, understand_world, education, kids), `slug` (unique per kind), `translations` (JSON keyed by language, holding title, summary and, for English only, longer text), `skill_area`, `availability` (available or coming_soon), `demand_rank` (optional integer), `rating` (optional, one decimal), `verified_count` (optional integer) and `parent` (optional, for a career or path that lists skills). `CourseModule` gains `level` (beginner, intermediate, advanced) and `estimated_minutes`. Existing rows and constraints are kept. Migrations are generated, read, and applied to the dev database after a `pg_dump` backup.
- [ ] A public, read-only API (no sign-in, throttled, cached) lists catalog items with filters `kind`, `skill_area`, `level`, `availability` and `q`, and returns one item by `kind` and `slug`. It returns the requested language with English fallback, and says which language it served.
- [ ] Counts on Explore ("All", "Available now", "Coming soon", per skill area, per tab) come from the database, never typed into a screen or a catalogue string. Because only a few items are seeded, the counts are small (for example "All (30)"). The spec's 8,258 and 13 are sample figures and are not reproduced.
- [ ] Search matches title and summary in the user's language and in English, ignores case, and returns results grouped by kind with a count per group. A query with fewer than 2 characters returns a kind message, not an error page.
- [ ] Deleted (soft-deleted) and unpublished items never appear. Under-13 content (kids kind) is clearly labelled and carries its age band.
- [ ] A seed adds a small sample catalog: about 8 skills with 3 or 4 levels, 6 careers that list their skills, 4 business niches, kids paths for ages 5 to 7, 8 to 10 and 11 to 13, 2 learning paths, 2 understand-the-world topics and 2 education paths. Most items are "coming soon", a few "available". Seed text and numbers are marked as sample content in `docs/seed-data.md`. Running the seed twice changes nothing.
- [ ] The seed also carries the sample numbers from the screen spec: the market-demand rank scores from Page 1 (for example Email marketing 84, Email campaign management 88, Retention marketing 80), and a rating and "people verified" count (4.7 and 1,240) on the Page 11 skill. A rating or count shows only when the item has one. Testimonials are not built.

### Support content (backend)
- [ ] Contact: a public POST stores the message (category, text, name, email or mobile, preferred language), emails it to the support address, and replies with a kind confirmation and a reference. It is throttled per address, rejects empty or oversized text, and never reveals whether an address belongs to an account.
- [ ] Help Centre: articles are stored with a category (learners, parents, teachers, experts, organisations, account and payments), a topic tag, translations and an optional "walkthrough" flag. A public API lists, searches and returns articles. The seed includes the FAQ and walkthrough titles named in Page 52, with English bodies written in the coaching voice.

### Screens (frontend)
- [ ] **Home (2):** replaces the interim home. Shows the hero with search, quick suggestions, the three doors (linking to the Phase 2 join pages), the four-step framework, the audience selector, the 13-and-over proposition, first steps, credential proof, the pricing hook and the FAQ. Pricing copy ("Rs 5,000") is read from one place and flagged for replacement when Phase 5 ships plan data.
- [ ] **Explore (1) at `/explore`** with tabs Find your path, By skill area, By career, Start a business, Learning paths, Understand the world, Education paths and For kids (routes `/explore/skills`, `/explore/careers`, `/explore/business`, `/explore/paths`, `/explore/world`, `/explore/education`, `/explore/kids`). Search, filter chips for level and availability, skill-area list with counts, a ranked skills table, and a Join DEP call to action. Empty results say what to try next.
- [ ] **Skill detail (11) at `/explore/<kind>/<slug>`:** headline, rating and people verified (when present), context grid, what you will be able to do per level with its real-world output, an interactive prerequisites checklist (kept on the device, no account), curriculum outline with lesson hours, the four verification steps, and a call to action that depends on availability (join, or "tell me when it's ready" for coming soon items, which sends the visitor to the contact form with the skill pre-filled).
- [ ] **Search (53) at `/search?q=`:** result count, group counts, result rows with kind, area and availability badge, sidebar filters, and the 404 search field from Phase 1 now lands here.
- [ ] **Help Centre (52) at `/help`** with search, popular topics, role categories, top learner questions and walkthrough guides; article pages at `/help/<slug>`.
- [ ] **Contact (22) at `/contact`** with the form, direct channels and the support links. The support email, WhatsApp number and hours appear as `[to confirm]` placeholders until you supply them.
- [ ] **About (20) at `/about`, Safeguarding (21) at `/safeguarding`, Legal (23) at `/legal` with tabs Privacy notice, Terms of service, Cookies policy and Refunds, Expert Code of Conduct (24) at `/expert-code-of-conduct`:** content follows the screen spec. Legal and safeguarding pages open with a "Plain-English summary"; the full legal text is `[text to confirm with adviser]`. The emergency number on Safeguarding is a `[to confirm]` placeholder. The age matrix, five gates, parental controls and escalation steps are shown as in Page 21.
- [ ] All new screens use only design tokens, logical CSS properties, the coaching voice, British English and no em or en dashes, in all four languages. Urdu mirrors correctly. Each new page has a title, one `h1`, labelled landmarks and visible focus.
- [ ] Public pages need no sign-in, and a signed-in user sees the same pages with the Phase 2 header state.
- [ ] Content that exists only in English (catalog bodies, help bodies, legal text) shows a short "This page is in English for now" note in the other three languages.

### Verification
- [ ] `makemigrations --check` is clean and the migrations are applied. The seed runs twice with identical counts.
- [ ] Only the tests named in the tasks are run. `tsc`, `vitest` (including the catalogue parity test) and `next build` pass. Screenshots of the new pages are checked in English and Urdu, light and dark, mobile and desktop.
- [ ] At the end, every changed file is committed on its own with its own message. Nothing is pushed. `.kiro/steering/DEP_Front_end_Design_System_and_checklist.md`, `docs/dep_screen_specifications.md` and the `catalog-course-module-models` spec edits stay out unless you say otherwise.

## Scope

### In Scope
- Pages 1, 2, 11, 20, 21, 22, 23, 24, 52, 53.
- Catalog fields, public catalog API, search, seed, translations for titles and summaries.
- Contact messages and Help Centre articles (models, API, seed).
- Updating `docs/seed-data.md` and the seed registry.

### Out of Scope
- Learner flow and anything that needs enrolment or progress (3B).
- Pricing (10), checkout (14), billing (28, 51), scholarships (19, 47).
- Safeguarding incident report (16) and its case management (50).
- Testimonials, and the "8,258 skills" scale. The page shows whatever the database holds.
- Expert, teacher, parent and organisation landing pages (`/for-*`); they stay as planned 404s.
- SMS or WhatsApp sending, file attachments on the contact form, a ticketing tool.
- Admin screens for editing catalog or help content (Django admin only for now).

## Dependencies

- Phase 1 shell, tokens and catalogue test; Phase 2 join pages and header state.
- Existing `Course`, `CourseModule` and `ModuleType` models (migrations `catalog` 0001 to 0004).
- Redis cache and email backend already configured. Support address, WhatsApp number, hours and emergency number are unknown and stay as placeholders.

## References

- Screen spec: #[[file:docs/dep_screen_specifications.md]] (Pages 1, 2, 11, 20 to 24, 52, 53)
- Roadmap: #[[file:.kiro/specs/dep-screens-01-foundation/requirements.md]]
- Phase 2 as built: #[[file:.kiro/specs/dep-screens-02-identity-roles/design.md]]
- Catalog models: #[[file:apps/catalog/models.py]]
- Routes: #[[file:frontend/src/lib/routes.ts]]
- Design system: #[[file:.kiro/steering/DEP_Front_end_Design_System_and_checklist.md]]
