# Requirements: DEP Screens, Phase 1: Foundation (design system, languages, public shell)

**Spec ID:** dep-screens-01-foundation (branch `dev` has no ticket ID, and `.kiro/specs/dev` is already used by the seed-data spec)
**Date:** 2026-10-29
**Status:** Draft

## Summary

Phase 1 of building every screen in #[[file:docs/dep_screen_specifications.md]]. It delivers what all later screens depend on: the DEP design system ported to the Next.js frontend (tokens, light and dark themes, fonts, the 11 components), multilingual support (English, Urdu, French, German, with right-to-left for Urdu), the public header and footer, and the error pages from Page 17 (404, 500, no access). No backend change in this phase. The existing sign-in, sign-up and dashboard pages keep working and take on the DEP look; they are rebuilt properly in Phase 2.

## Affected Services

- `frontend/` only (`src/app`, `src/lib`, new `src/styles`, `src/components`, `src/i18n`, `messages/`).
- No backend, migration or seed change. Backend work starts in Phase 2.

## Roadmap (context only; each phase gets its own spec folder and approval gates)

| Phase | Scope (page numbers from the screen spec) | Backend delivered |
| --- | --- | --- |
| 1 Foundation (this spec) | Design system, languages, public shell, 17 (404, 500, no access) | None |
| 2 Identity and roles | 6, 13, 15 | New roles plus ABAC attributes (age band, guardian link, consent), role switching, seed users per role, preferred language on the user |
| 3 Public site, Explore, catalog | 1, 2, 11, 20, 21, 22, 23, 24, 52, 53 | Catalog read API on `Course` and `CourseModule`, search, translated catalog content, seed catalog |
| 4 Learning core | 3, 18, 25, 26, 42, 43, 54, 55, 56, 57 | Enrolment, progress, submissions, pre-check, reviews, Orbits, streaks, leaderboards, credentials, seed |
| 5 Billing and scholarships | 10, 14, 19, 28, 47, 51 | Plans, trials, invoices, family discounts, scholarship applications, seed |
| 6 Family and kids | 16, 29, 30, 31, 32, 59, 60 | Families, children, consents, teacher access, safeguarding reports, seed |
| 7 Teacher | 33, 34, 35 | Classes, rosters, tasks, approvals, seed |
| 8 Expert | 4, 5, 27, 36, 37, 38, 39, 40, 41 | Review queue, calibration, standards, mentoring, earnings, curriculum proposals, seed |
| 9 Coordinator and admin | 44, 45, 46, 48, 49, 50 | Cohorts, matching, vetting, content manager, users hub, safeguarding cases, seed |
| 10 Community and outcomes | 7, 8, 9, 58 | Groups, posts, follows, service projects, outcome ledger, seed |

Page 12 (sitemap) is not a screen. It supplies the route list.

## User Stories

- As a visitor, I want DEP in English, Urdu, French or German, with the right reading direction, so that I can use it comfortably in my language.
- As a visitor, I want the same header and footer on every public page, so that I can always find my way.
- As a visitor who reaches a missing page, I want a kind explanation and a clear next step, so that I don't feel lost.
- As a frontend developer, I want tokens and typed components that match the design system, so that every later screen is built from the same parts.
- As a maintainer, I want one message catalogue per language with an automatic check that none is missing keys, so that translations cannot silently drift.
- As a keyboard or screen-reader user, I want visible focus, landmarks and a skip link, so that I can use every page without a mouse.

## Acceptance Criteria

### Tokens, themes and fonts
- [ ] Every token in Appendix A of #[[file:.kiro/steering/DEP_Front_end_Design_System_and_checklist.md]] exists as a CSS custom property with the exact value, in light and dark; kids tokens are single-valued.
- [ ] Light and dark themes follow the visitor's OS preference with no flash of the wrong theme on first paint, and a `data-theme` attribute overrides it (for the Settings screen in Phase 2).
- [ ] Kids components (`KidsPanel`, `KidsCard`, `KidsSticker`) render light in both themes.
- [ ] Public Sans (400 to 800) and Fredoka (500 to 700) are self-hosted by the framework font loader. No runtime request goes to Google Fonts.
- [ ] Urdu pages use an Arabic-script font (proposed: Noto Naskh Arabic) for body, headings and kids headings, because Public Sans and Fredoka have no Urdu glyphs. It loads only for `ur`. Needs your approval (see Open Questions).

### Components
- [ ] `Button`, `Badge`, `Card`, `ProgressBar`, `LevelRing`, `StreakBadge`, `Avatar`, `LeaderboardRow`, `KidsPanel`, `KidsCard`, `KidsSticker` exist as typed React components with the props in the design system's `index.d.ts`, plus the `LEVELS` and `KID_BANDS` constants.
- [ ] Each follows its design-system guidelines, including: `Button` with `href` renders a link and otherwise a real `button`; `Badge` `verified` carries a tick; `ProgressBar` always has an accessible label; `StreakBadge` shows the count only above 1 and greys the flame when `active={false}`; `Avatar` draws geometric shapes only, the same for the same seed; `LeaderboardRow` marks the viewer's row and is never a link; `LevelRing` at level 6 shows a full ring and "top level reached".
- [ ] Components use token colours only. The one exception is the fixed navy and greys inside the always-light kids theme, as in the source stylesheet.
- [ ] Components contain no hard-coded user-facing text. Labels such as "Orbits", "(you)", "N Orbits to Practitioner", level names, age-band names and screen-reader text come from the message catalogue. Numbers use the active locale's formatting.
- [ ] Touch targets are at least 44px and the focus ring is 2px `--focus` with a 2px offset. States are never shown by colour alone.

### Languages
- [ ] Launch locales: `en` (default, British English), `ur` (right-to-left), `fr`, `de`. Adding a locale takes one catalogue file and one config entry, with no component changes.
- [ ] Each locale has its own URL on public pages, with canonical and `hreflang` alternate links. A first visit picks the locale from the browser's `Accept-Language`, and an explicit choice is remembered.
- [ ] A language switcher is visible on every public page. It lists languages by their own names (English, اردو, Français, Deutsch), changes the locale, and keeps the visitor on the same page.
- [ ] `<html>` carries the correct `lang` and `dir`. All new CSS uses logical properties (inline-start and inline-end, not left and right), and direction-bearing icons and arrows mirror in right-to-left.
- [ ] Plurals, numbers, dates and currency use the active locale. Currency keeps the brand format (`Rs 5,000`). Urdu uses Latin digits.
- [ ] Layouts tolerate text about 40% longer than English (German) at a 360px-wide screen with no clipped or overlapping text.
- [ ] The API client sends the active locale as `Accept-Language`.
- [ ] An automated check fails the test run if any locale is missing a key that `en` has, and if any catalogue text contains an em dash or en dash.
- [ ] Brand terms stay untranslated: DEP, Wertec, Orbits (see Open Questions).

### Public shell
- [ ] The header shows the brand, then Explore, For learners, For parents, For experts, For organisations, Pricing, Sign in, and Join DEP as the single primary button, as listed under "Standard Public Header" in the screen spec.
- [ ] On narrow screens the navigation collapses into a menu button that works with keyboard and screen reader, closes on Escape, and returns focus to the button.
- [ ] The footer shows the brand blurb, `© {current year} Wertec`, the four columns (Explore, Join, Trust, About) and the utility line (Privacy and terms, Safeguarding, Report a concern), as listed under "Universal Footer Elements" in the screen spec.
- [ ] A skip-to-content link, one `main` landmark, labelled `nav` landmarks, and `aria-current="page"` on the active link are present.
- [ ] Links to pages that do not exist yet point at their planned routes from one route list and show the branded 404 until their phase ships.

### Error pages (Page 17)
- [ ] The 404 page matches the screen spec: "Page not found" eyebrow, "We couldn't find that page", the subtitle, a search field, and links to home, browse all paths, Help centre, Contact us and Report a concern.
- [ ] A 500 page ("Something went wrong") and a no-access page follow the coaching voice: say what happened, then one next step, never blame. Their wording is mine and needs your review.
- [ ] All three render in all four languages and both themes.

### Existing pages and quality gates
- [ ] Sign-in, sign-up, organisation sign-up and dashboard behave as today and take on DEP tokens and fonts in both themes, with no blue accent. Their copy stays English until Phase 2 rebuilds them.
- [ ] The two existing test files pass without edits to their assertions.
- [ ] `npm run typecheck`, `npm test` and `npm run build` in `frontend/` all pass.
- [ ] Design rules hold across all new work: British English, sentence case, no em or en dashes, no emoji, no gradients, links underlined, one coral accent per view.

## Scope

### In Scope
- Tokens, themes, fonts, the 11 components, constants.
- Locale routing, catalogues for the four launch languages, language switcher, right-to-left support.
- Public header, footer, skip link, route list.
- 404, 500 and no-access pages.
- Re-skin of existing pages with no behaviour change.

### Out of Scope
- Any backend, migration, model, role or seed change (Phase 2 onward).
- Translating existing sign-in and sign-up copy or the API client's English error strings (Phase 2).
- Translating backend or catalog content (Phase 2 for user-facing API messages, Phase 3 for catalog content).
- Form, tab, table, toggle and dialog primitives. Each is added in the first phase that needs it, using existing tokens only.
- Theme toggle UI (Settings, Phase 2), maintenance and offline pages, empty states.
- Component or page tests beyond the catalogue check and the existing tests (default; see Open Questions).

## Dependencies

- Next.js 16.4.3, React 19.3.1, TypeScript 5.9.3, Vitest 5.0.5 (installed versions).
- An i18n library or a small in-house loader. Chosen in the design step; a new dependency needs your approval.
- Logo files (see Open Questions).
- No external services (Stripe, QBO, Elasticsearch and so on).

## Open Questions (please answer or accept the default)

1. **Logo.** The repo has no logo files. Please add `DEP lockup coral.png` and `DEP icon coral.png` (SVG preferred) to `frontend/public`. Until then the header shows a plain text "DEP" and "by Wertec" as a temporary stand-in. I will not redraw the logo.
2. **Urdu font.** Default: Noto Naskh Arabic, which extends the design system (Public Sans has no Urdu). Noto Nastaliq Urdu is the more traditional style but its tall glyphs break the fixed line heights.
3. **More languages ("etc.").** Default: only en, ur, fr, de now. Tell me any others and I will include them. Each extra language needs its own translated catalogue.
4. **Translation quality.** I will draft Urdu, French and German. They need review by a native speaker before launch, especially the coaching voice. Default: "Orbits" stays in Latin script in every language as a brand term.
5. **URL scheme.** Default: locale in the path (`/ur/pricing`) for search indexing per language. This moves the existing routes under a locale segment, and `/sign-in` redirects to `/en/sign-in`.
6. **Tests.** Default: only the catalogue check plus the existing tests. Say so if you want component and page tests written too.
7. **Placeholder search.** The 404 search field submits to `/search`, which is built in Phase 3 and shows the 404 until then.

## References

- #[[file:docs/dep_screen_specifications.md]] (Global Navigation and Universal Elements; Page 12 sitemap; Page 17)
- #[[file:.kiro/steering/DEP_Front_end_Design_System_and_checklist.md]]
- #[[file:frontend/src/app/layout.tsx]]
- #[[file:frontend/src/app/globals.css]]
- #[[file:frontend/src/lib/api.ts]]
- #[[file:frontend/next.config.ts]]
