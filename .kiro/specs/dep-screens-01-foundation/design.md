# Design: DEP Screens, Phase 1: Foundation (design system, languages, public shell)

**Spec ID:** dep-screens-01-foundation
**Date:** 2026-10-29
**Status:** Draft

## Overview

Frontend-only change in `frontend/` (Next.js 16.4.3, React 19.3.1). Five pieces:

1. **Design tokens and styles** ported from #[[file:.kiro/steering/DEP_Front_end_Design_System_and_checklist.md]] (Appendix A and B) into plain global CSS.
2. **Eleven typed React components** plus `LEVELS` and `KID_BANDS`, with all text taken from message catalogues.
3. **Locale routing** with `next-intl`: `/{locale}/...`, four launch languages, right-to-left for Urdu.
4. **Public shell**: skip link, header with mobile menu and language switcher, footer.
5. **Error pages**: 404, 500, no access.

The existing pages move under the locale segment and are re-skinned through scoped legacy CSS. Their code and tests are not edited.

The open questions in the requirements were not answered, so this design uses the stated defaults: Noto Naskh Arabic for Urdu, locales `en` `ur` `fr` `de`, locale in the URL path, only the catalogue check as new test, and a text stand-in for the logo.

## Key decisions

| Decision | Choice | Why | Rejected |
| --- | --- | --- | --- |
| i18n library | `next-intl` 4.14.9, pinned like the other dependencies | Peer ranges include Next 16 and React 19 (checked with `npm view`). Gives prefix routing, `Accept-Language` negotiation, a locale cookie, ICU plurals, typed keys and `hreflang` Link headers. | `react-intl` or `i18next` (no routing, more glue). In-house loader (re-implements plurals, negotiation, alternates). |
| Cost of that choice | Its dependency list includes `@swc/core` and `@parcel/watcher`, used only by extraction features we will not use. | Heavier install; no runtime effect. | none |
| Routing | `localePrefix: always`, in `src/proxy.ts` (`middleware.ts` was renamed `proxy.ts` in Next 16) | Each language gets its own indexable URL. Unprefixed legacy links such as `/sign-in` redirect to the visitor's language. | Cookie-only locale (one URL for all languages, no per-language indexing). |
| Reading the locale | `next/root-params` (on by default since Next 16.3; present in the installed 16.4.3) | Pages stay statically rendered without calling `setRequestLocale` in every file. | `setRequestLocale` (legacy API). |
| Theme | Small inline script sets `data-theme` before first paint; tokens as in Appendix A | Works on every browser, one copy of the dark values. Without JavaScript the page stays light. | CSS `light-dark()` (fails on browsers older than early 2024, and older Android phones are likely in the audience). Dark block copied into a media query (the two copies can drift). |
| Fonts | `next/font/google`, self-hosted by Next at build time | No request to Google at runtime. The Urdu font uses `preload: false` and a script subset, so English pages never download it. | `@import` of Google Fonts as in the source bundle (runtime third-party request on a children's platform). |
| CSS | Global stylesheets with the design system's `dep-*` class names, split into files | Stays diffable against the source stylesheet. No new tooling. | CSS Modules or Tailwind (diverge from the source of truth, new tooling). |
| Language switcher | Disclosure button that opens a list of real links | Works without JavaScript, crawlable, no surprise page change. | A `<select>` that navigates on change. |
| Component text | `useTranslations` inside components that own text; plain props for text the caller owns (`label`, `children`) | One catalogue, no hard-coded English. | Passing every string as a prop (repetitive). |

## Architecture

```
frontend/
  messages/en.json ur.json fr.json de.json
  next.config.ts                      wrapped with createNextIntlPlugin()
  public/brand/                       empty; logo files go here (see Logo)
  src/
    proxy.ts                          locale negotiation and redirects
    i18n/routing.ts navigation.ts request.ts metadata.ts messages.test.ts
    types/next-intl.d.ts              typed locale and message keys
    lib/cx.ts routes.ts               class joiner; all planned paths
    lib/api.ts                        + Accept-Language (2 lines)
    styles/tokens.css base.css components.css shell.css legacy.css
    components/dep/                   Button Badge Card ProgressBar LevelRing StreakBadge
                                      Avatar LeaderboardRow KidsPanel KidsCard KidsSticker
                                      constants.ts index.ts
    components/shell/                 SiteHeader NavMenu LanguageSwitcher SiteFooter Logo
                                      ErrorState icons useDisclosure
    app/
      global-error.tsx                last-resort 500
      [locale]/
        layout.tsx                    the root layout (html, fonts, theme script, shell)
        not-found.tsx error.tsx
        [...rest]/page.tsx            calls notFound() so unknown paths get the localised 404
        no-access/page.tsx
        (legacy)/layout.tsx           wraps children in <div class="legacy">
        (legacy)/page.tsx dashboard/ sign-in/ sign-up/     moved with git mv, unedited
```

`src/app/layout.tsx` and `src/app/globals.css` are deleted. Route groups in parentheses do not change URLs.

## Locale routing and i18n

**`routing.ts`** exports `routing = defineRouting({ locales: ['en','ur','fr','de'], defaultLocale: 'en' })` and `LOCALE_META`, one entry per locale:

| Locale | `dir` | Native name | Intl tag |
| --- | --- | --- | --- |
| en | ltr | English | en-GB |
| ur | rtl | the Urdu word for Urdu, in Arabic script | ur-PK-u-nu-latn (Latin digits) |
| fr | ltr | Francais (with cedilla) | fr-FR |
| de | ltr | Deutsch | de-DE |

Adding a language means one `messages/xx.json`, one entry in `locales`, one in `LOCALE_META`, and (for a new script) one font.

**`proxy.ts`**: `createMiddleware(routing)` with matcher `'/((?!api|trpc|_next|_vercel|.*\\..*).*)'`. `/api/*` is excluded, so the existing `/api` rewrite in `next.config.ts` and the same-origin refresh cookie are untouched. The proxy also sets the locale cookie and the `Link` header with `hreflang` alternates.

**`request.ts`**: reads the locale from `next/root-params`, validates with `hasLocale`, loads `messages/{locale}.json`, and sets `formats` and `timeZone: 'Asia/Karachi'`. Currency uses the brand format `Rs {amount}` written in the message, with the number formatted by `{amount, number}`.

**`types/next-intl.d.ts`** augments `AppConfig` with `Locale` and `Messages = typeof en.json`. A wrong key becomes a type error, so `npm run typecheck` guards English keys.

**`metadata.ts`** exports `localeAlternates(locale, path)`, which returns `alternates.canonical` and `alternates.languages` (including `x-default`) for `generateMetadata`. The layout sets `metadataBase` from the new env var `NEXT_PUBLIC_SITE_URL` (added to `.env.example`, default `http://localhost:3000`). Phase 1 uses it on the home page only; later public pages call it.

**`api.ts`**: `post()` adds `Accept-Language: document.documentElement.lang` when that is non-empty (browser only; empty in the existing tests, so nothing changes there). The backend starts honouring it in Phase 2.

### Catalogue

Namespaces: `Meta`, `Common`, `Nav`, `Footer`, `Errors`, `Dep`.

- `Nav`: `main` (aria label), `explore`, `forLearners`, `forParents`, `forExperts`, `forOrganisations`, `pricing`, `signIn`, `joinDep`.
- `Footer`: `label`, `brandBlurb`, `copyright` (takes `{year}`), four column titles with their links, and the three utility links.
- `Errors`: `notFound`, `serverError`, `noAccess` (text in the table below).
- `Dep`: `orbits`, `orbitsToLevel` (`{count, number}` and `{level}`), `nextLevel`, `topLevel`, `you`, `achievedTimes` (plural), `levelAria`, `avatarAria`, `progressAria`, `levels.{starter..industryReady}.{name,rule}`, `bands.{ages5to7..standard}`.

Rules for every locale: sentence case; no em or en dashes; the typographic apostrophe (U+2019) where English has one; "DEP", "Wertec" and "Orbits" stay as written; labels such as the eyebrow are written in sentence case and upper-cased by CSS, so scripts without case are not affected.

**`messages.test.ts`** (the only new test; a plain Vitest file with no component rendering). For `ur`, `fr` and `de` it asserts: the flattened key set equals the `en` key set; each key uses the same ICU placeholder names as `en`; no value contains U+2014 or U+2013. It runs under the existing `npm test`.

Translations for `ur`, `fr` and `de` are my draft and need native review before launch.

## Layout, theme and fonts

`app/[locale]/layout.tsx` (server component, the root layout):

- Validates `locale` with `hasLocale`, else `notFound()`. Exports `generateStaticParams` (all locales) and `revalidate = 86400`, so the footer year cannot go stale for more than a day on `next start`.
- `<html lang={locale} dir={LOCALE_META[locale].dir} className={fontVariables} suppressHydrationWarning>`. `suppressHydrationWarning` is needed because the theme script sets an attribute before React hydrates.
- `<head>` holds the theme script: reads cookie `dep-theme` (`light` or `dark`), otherwise `prefers-color-scheme`, and sets `document.documentElement.dataset.theme`. Nothing sets that cookie yet; the Settings screen will (Phase 2). If a strict Content-Security-Policy is added later, the script needs a nonce.
- `<body>`: `NextIntlClientProvider`, skip link, `SiteHeader`, `<main id="main" tabIndex={-1}>`, `SiteFooter`.
- `generateMetadata`: translated default title and description, `metadataBase`.

**Fonts** (`next/font/google`): Public Sans (400 to 800) and Fredoka (500 to 700) with `latin` and `latin-ext`; Noto Naskh Arabic (400 to 700) with `arabic`, `preload: false`. Each exposes a CSS variable on `<html>`. The tokens keep the design system's stack and put the loaded font first: `--font-sans: var(--font-public-sans), "Public Sans", "Segoe UI", system-ui, sans-serif`. For `html[lang="ur"]` both `--font-sans` and `--font-kids` start with `var(--font-urdu)`. Font availability was checked in Next's bundled font list. `next build` needs network access to fetch the font files once; if the build host has none, switch to `next/font/local` with committed files.

## Styles

| File | Contents |
| --- | --- |
| `tokens.css` | Appendix A verbatim: `:root, [data-theme="light"]`, `[data-theme="dark"]`, spacing, radii (including `--Full`), shadows (including `--shadow`), font families. |
| `base.css` | Box-sizing reset, `body` (body style, `--ground`, `--ink`), links (ink, 600 weight, underlined), global `:focus-visible` ring (2px `--focus`, 2px offset), `.skip-link`, `.visually-hidden`, `.icon-dir` (mirrors in RTL), the type scale as `.t-display .t-h1 .t-h2 .t-h3 .t-body-lg .t-body .t-small .t-label .t-number .t-kids-title .t-kids-heading .t-kids-label`. |
| `components.css` | Appendix B, adjusted as listed under Components. |
| `shell.css` | Header, menu panel, language switcher, footer, error state. |
| `legacy.css` | The old `globals.css` rules, each prefixed with `.legacy` and rewritten with tokens. |

**Right-to-left and Urdu typography.** All new CSS uses logical properties (`margin-inline`, `padding-inline`, `inset-inline-end`, `text-align: start` or `end`, `border-start-*`). Two variables handle script differences:

- `--track` is 1 by default and 0 for Urdu. Every `letter-spacing` is written `calc(<value>em * var(--track, 1))`, because letter-spacing breaks the joined letters of Arabic script.
- `--lh` is 1 by default and 1.3 for Urdu. Line heights are written `calc(<px> * var(--lh, 1))`, because Naskh has taller ascenders and marks than the fixed Latin line heights allow.

**Longer words and small screens.** `hyphens: auto` and `overflow-wrap: break-word` on headings and card titles (German). Buttons use `min-height: 44px` with block padding, so labels can wrap to two lines. Badges may wrap (the source stylesheet forbids it). The design system gives desktop sizes only, so `display` and `h1` get one extension: `font-size: clamp(40px, 9vw, 64px)` and `clamp(30px, 6vw, 40px)`. Your call whether to keep that extension.

**Legacy pages.** `.legacy` wrapper (from `(legacy)/layout.tsx`) restores their centred card layout. Mapping: `--primary` to `--action`, `--primary-dark` to `--action-hover`, `--danger` to `--critical`, `--muted` to `--ink-muted`, card background to `--surface`, input borders to `--line-strong`, alert and notice backgrounds to `--critical-tint` and `--success-tint`, selected role to `--trust-tint`, button text to `--on-action`. The old global `main`, `button`, `input` and `a` rules no longer leak into the new components.

## Components and Interfaces

All in `src/components/dep/`, one file each, typed with the props from the design system's `index.d.ts`. Behaviour follows the guidelines in the steering file. Changes from the source `bundle.js`:

| Change | Reason |
| --- | --- |
| TSX with named prop types, `cx()` helper | Type safety. |
| Text from the catalogue: LevelRing (level name, "N Orbits to X", "Next: X", "Top level reached", aria label), LeaderboardRow ("Orbits", "(you)"), StreakBadge (times aria), Avatar (default aria label), ProgressBar (percentage via the number formatter) | No hard-coded English; `toLocaleString('en-GB')` replaced by the active locale. |
| `Button` with an `href` starting `/` renders next-intl `Link` (keeps the locale); other hrefs render `<a>` | Locale-aware navigation. |
| Kids components set `data-theme="light"` on their root | Always light, whatever the page theme (tokens re-resolve on that element). |
| `KidsPanel` scatter uses `inset-block-start` and `inset-inline-end`, and mirrors in RTL | RTL. |
| `LeaderboardRow` orbits column uses `text-align: end` | RTL. |
| `Avatar` keeps the exact `hashSeed` algorithm and shape table | The same learner keeps the same avatar as in the design system preview. |
| `LEVELS` and `KID_BANDS` keep `n`, `tone`, `shape` and add a `key`; display names come from `Dep.levels` and `Dep.bands` | Names are translated. |

Components that only render are server-compatible. `useTranslations` works in them without `'use client'`. `Button`, `LeaderboardRow` and the others need no client code because they hold no state or handlers; `Button`'s `onClick` prop makes it client-only when used, which is the caller's concern.

## Public shell

**`routes.ts`** is the only place paths are written. Entries marked "exists" are served today; the rest show the localised 404 until their phase.

| Key | Path | State |
| --- | --- | --- |
| home | `/` | exists (legacy landing) |
| signIn | `/sign-in` | exists |
| join | `/sign-up` | exists; Phase 2 changes it to `/join` |
| joinLearner | `/sign-up/user` | exists |
| explore, skills, careers, business, kids | `/explore`, `/explore/skills`, `/explore/careers`, `/explore/business`, `/explore/kids` | Phase 3 |
| forLearners, forParents, forExperts, forOrganisations | `/for-learners`, `/for-parents`, `/for-experts`, `/for-organisations` | Phase 3 |
| joinParent, joinExpert, scholarships | `/join/parent`, `/join/expert`, `/scholarships` | Phases 2 and 5 |
| pricing, about, help, contact, legal | `/pricing`, `/about`, `/help`, `/contact`, `/legal` | Phases 3 and 5 |
| checkCredential, safeguarding, expertCode, outcomeLedger, reportConcern | `/verify`, `/safeguarding`, `/expert-code-of-conduct`, `/outcome-ledger`, `/report-a-concern` | Phases 3, 4, 6, 10 |
| search | `/search` | Phase 3 |

**`SiteHeader`** (server) renders `<header>`: `Logo`, then a `div#site-menu` containing `<nav aria-label>` (the six links plus Sign in) and `LanguageSwitcher`, then the `Join DEP` primary `Button` and the menu toggle. `NavMenu` (client) owns the toggle, open state and active-link marking via next-intl `usePathname()` and `aria-current="page"`; the active link is also bolder, not only recoloured.

- At 1100px and wider the panel is an inline row (links, Sign in, language switcher, then Join DEP). Below 1100px the panel is a dropdown under the header, and only the logo, Join DEP and the menu toggle show in the bar. 1100px is written once, in `shell.css`, and was chosen so German labels fit; confirm during review.
- Closed on narrow screens means `display: none`, so the links leave the tab order and the accessibility tree.
- `useDisclosure` (shared by the menu and the language switcher) provides: toggle, Escape closes and returns focus to the trigger, closing on link click and on route change, and closing on a click outside.

**`LanguageSwitcher`** (client): trigger shows a globe icon and the current language's native name; the list holds one `Link` per locale (`href` = current pathname, `locale`, plus `lang` and `hrefLang` set to that locale, `aria-current="true"` on the active one). Choosing one navigates and the proxy stores the locale cookie.

**`SiteFooter`** (server): `<footer>` with the brand blurb, four columns each headed by an `h2` (label style) over a list of links, the copyright line with `new Date().getFullYear()`, and the utility row. Copy and link order follow the screen spec exactly.

**`Logo`**: a link home. Until logo files exist it shows the text treatment the design system's own cover uses (Public Sans 800 "DEP", tight tracking, `--ink`) with "by Wertec" beside it in `--ink-muted` and smaller. When `DEP lockup coral.png` arrives, only `Logo.tsx` changes. Heads-up: the supplied lockup has its navy wordmark and light ground baked in, and the dark-theme header background is `--surface` (#112233, the same navy). A raster lockup will not read in dark mode; an SVG with a separable wordmark colour is needed.

**Icons** (`icons.tsx`): inline stroke SVGs, 2px, round caps, `currentColor`: menu, close, globe, chevron. No emoji.

## Error Handling

All three use one `ErrorState` component (eyebrow in label style, title, body, actions). English text below; `ur`, `fr`, `de` follow it. Wording is mine and needs your review.

| Page | Eyebrow | Title | Body | Actions |
| --- | --- | --- | --- | --- |
| 404 (`not-found.tsx`) | Page not found | We couldn't find that page | The link may be old, or the page may have moved. Nothing you've done is lost. | Search field "Search skills, careers and businesses" with Search button; primary "Go to the home page"; secondary "Browse all paths"; text links Help centre, Contact us, Report a concern |
| 500 (`error.tsx`, client) | Something went wrong | That didn't work. Let's try again. | It's on our side, not yours. Nothing you've done is lost. | Primary "Try again" (calls `reset`); secondary "Go to the home page" |
| No access (`no-access/page.tsx`) | No access | This area isn't open to your account | You may need to sign in, or to use a different role. If you think this is a mistake, tell us and we'll look into it. | Primary "Sign in"; secondary "Contact us" |

- The 404 search is a plain `GET` form to `/{locale}/search` with `role="search"`, so it works without JavaScript. `/search` shows the 404 until Phase 3.
- `[...rest]/page.tsx` calls `notFound()` so unknown paths under a valid locale render the localised 404 inside the normal header and footer.
- `global-error.tsx` replaces the whole layout, so it renders its own `<html>`, imports the style files, takes the language from the first URL segment (falling back to `en`) and reads `Errors.serverError` from the catalogues with `createTranslator`. It is the last resort only.
- `no-access` is a normal page (status 200, `robots: noindex`). Phase 2 can redirect to it, and can switch to Next's `forbidden()` once that is stable.

## Existing pages

Moved with `git mv` into `app/[locale]/(legacy)/`: `page.tsx`, `dashboard/`, `sign-in/`, `sign-up/` (including both test files). No source line in them changes. They still use plain `<a href="/sign-in">` and `router.replace("/dashboard")`; the proxy redirects those to the visitor's language, which keeps the existing test assertions (`href="/sign-up/user"`, `replace("/sign-in?registered=1")`) true. Their copy stays English at every language URL until Phase 2 rebuilds them.

## Data Models

None. No model, migration, endpoint, task, index or seed change.

## Permissions and auth

No change. `Role` in `src/lib/auth.ts` stays `learner | teacher | admin`; Phase 2 widens it with the new roles. The only auth-adjacent change is the `Accept-Language` request header.

## Backend changes

None in this phase. The `Accept-Language` header is sent now so that Phase 2 (Django `LocaleMiddleware` and translated API messages) needs no further frontend change.

## Config and dependency changes

- `package.json`: add `next-intl` 4.14.9 (needs your approval as a new dependency).
- `next.config.ts`: wrap the existing config with `createNextIntlPlugin()`; the `API_URL` rewrite stays as is.
- `.env.example`: add `NEXT_PUBLIC_SITE_URL`.
- Delete `src/app/layout.tsx` and `src/app/globals.css` after their content moves.

## Testing Strategy

Done by me:
- `npm run typecheck`, `npm test` (2 existing files plus `messages.test.ts`), `npm run build`.
- One-off script (not committed) that parses Appendix A in the steering file and checks every token in `tokens.css` has the same value, light and dark.
- `next start` and `curl` per locale: `<html lang dir>` correct (`ur` is `rtl`); `Link` header has `hreflang` alternates; an unprefixed `/sign-in` redirects; an unknown path returns 404 in the right language; `/api/...` is not redirected; built CSS and HTML contain no `fonts.googleapis.com`.
- A repo search of new CSS for physical properties (`left`, `right`, `margin-left` and similar) and of catalogues for dashes.

Needs your eyes, because I cannot drive a browser here: dark theme, Urdu layout, German at 360px and at 1100px, the mobile menu with a keyboard and a screen reader, and the legacy pages' new look.

## Risks and notes

- The logo and its dark-theme problem (see Logo).
- Machine-drafted translations and error-page wording need native and editorial review.
- A functional locale cookie is stored by next-intl. It holds no personal data, but mention it in the privacy copy written in Phase 3.
- `display` and `h1` use responsive sizes the design system does not define.
- The `revalidate` setting assumes the app runs with `next start`, not a static export.
- Links to unbuilt pages (most of the header and footer) lead to the 404 until their phases ship.

## As built (deviations from the approved design)

Recorded 2026-10-29 after implementation. Layout, header and font behaviour were measured in headless Chrome (screenshots at 360, 390, 1280 and 1440px, light and dark, all four languages), which changed several decisions above.

| Area | Design said | Built | Why |
| --- | --- | --- | --- |
| Header breakpoint | Inline row from 1100px | Inline row from **1280px** | Measured narrowest one-line width: English 1160px, Urdu 1180px, German 1260px. French did not fit at any width (see next row). |
| French nav labels | "Pour les apprenants", "Pour les parents", "Pour les experts", "Pour les organisations" | "Apprenants", "Parents", "Experts", "Organisations" in the header; the full wording is not used elsewhere yet | The long labels plus the 1280px bar cap overflowed at every viewport width. |
| Urdu line height | `calc(px * var(--lh))` with `--lh: 1.3` | `max(ratio, var(--lh-min))` with `--lh-min: 1.7` for Urdu | The multiplier compounded with the body ratio (1.6) and gave about 2.1x spacing. A floor fixes tight headings without inflating body text. |
| Urdu font stack | Urdu font first | **Public Sans first**, then Noto Naskh Arabic | Next's Naskh files include Latin ranges, so Latin letters on Urdu pages rendered in a serif style. |
| Mobile header | Not specified | Menu button is icon-only below 480px (label kept for screen readers); Join DEP and Close menu never wrap | At 360 to 390px the labels wrapped to two lines in German. |
| `LOCALE_META` | Included an Intl tag per locale | No Intl tag | Urdu already formats with Latin digits in `Intl` (checked with Node), so no override is needed. |
| `LEVELS` | `{ n, key, ruleKey }` | `{ n, key }` | The rule text is read from `Dep.levels.<key>.rule`. |
| Extra files and keys | none | `components/dep/icons.tsx` (flame, tick); `Common.homeAria`; `Footer.utility.label` | Needed by the components and by landmarks. |
| Small behaviours | none | `Avatar alt=""` is decorative (hidden from assistive tech); `ProgressBar` falls back to `Dep.progressAria`; streak count and footer copyright set their own text direction | Correct reading order in right-to-left. |

### Known limitation: server HTML of 404 pages

When a page calls `notFound()`, Next.js 16.4.3 sends the correct status (404) and `noindex`, but the server HTML is an empty `__next_error__` shell. The localised 404 appears after hydration. It happens even with a bare layout, no proxy and no `next-intl` plugin, and the same behaviour is reported for Next 14 to 16.5 (vercel/next.js issue 99793). Without JavaScript the 404 page is blank and has no `lang`. A `loading.tsx` workaround turns it into a soft 404 with status 200, which is worse, so it was not used.

### Other notes

- Canonical links: `localeAlternates()` exists but no page uses it yet (the moved pages were not edited). `hreflang` alternates come from the `Link` header the proxy sets.
- Logo: a text stand-in is in use. The lockup PNG will not read on the dark header, so an SVG with a separable wordmark colour is still needed.
- Not tested here: keyboard and screen-reader use of the menu, real phones, native-speaker review of `ur`, `fr`, `de`.
- Verification run: `tsc --noEmit` clean; 21 tests pass (the 2 existing files are pure renames, plus the catalogue check); `next build` passes; all 103 tokens match Appendix A in light and dark; HTTP probes on `next start` (language and direction per locale, redirects, `Accept-Language` and cookie negotiation, 404 per language, `noindex`, `/api` untouched); no physical-direction CSS, no Google font hosts, no dashes, emoji or gradients in new code.
