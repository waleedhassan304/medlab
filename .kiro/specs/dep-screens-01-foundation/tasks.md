# Tasks: DEP Screens, Phase 1: Foundation (design system, languages, public shell)

**Spec ID:** dep-screens-01-foundation
**Date:** 2026-10-29
**Status:** Complete except the logo files (waiting on you)

Requirements: #[[file:.kiro/specs/dep-screens-01-foundation/requirements.md]]
Design: #[[file:.kiro/specs/dep-screens-01-foundation/design.md]]

All paths are relative to `frontend/` unless they start with `.kiro/` or `docs/`. `<FE>` means run in `frontend/`. Requirement tags below are the headings under Acceptance Criteria: **Tokens**, **Components**, **Languages**, **Shell**, **Errors**, **Gates** (existing pages and quality gates).

Constraints for every task (and every sub-agent prompt):
- Follow `design.md`. Colours come from tokens only. British English, sentence case, no em or en dashes, no emoji, no gradients.
- New CSS uses logical properties only (no `left`, `right`, `margin-left`, `padding-right`, `text-align: left` or `right`).
- Touch only the files named in the task. The existing source in the moved pages and the two existing test files must not change.
- No other new dependency than `next-intl`.

## Pre-Implementation

- [x] Requirements reviewed and approved
- [x] Design reviewed and approved (includes the new `next-intl` dependency, the headline-size extension and the 1100px menu breakpoint)
- [x] Open-question defaults accepted by approving the design (Noto Naskh Arabic, locales en ur fr de, locale in path, catalogue check as only new test, text stand-in logo)
- [ ] Logo files added to `public/brand/` (not blocking; the text stand-in is used until they arrive)

## Execution batches

| Batch | Tasks | Mode | Why |
| --- | --- | --- | --- |
| 1 | 1, 2 | Sequential, one agent | Shared config files; `en.json` defines the keys everything else uses |
| 2 | 3, 4, 5 | Parallel | Different files, no shared imports at write time |
| 3 | 6, 7 | Parallel (6.1 to 6.3 and 7 as separate agents), then 6.4 | Need batch 2 outputs (messages, `cx`, `routes`, class names) |
| 4 | 8 | Sequential | Moves files and wires everything together |
| 5 | 9, 10 | Sequential | Verification, then commit |

After each batch: run `get_diagnostics` on the files it touched and fix import or duplicate-definition problems before the next batch.

## 1. Dependency and configuration

- [x] 1.1 Add the dependency
  - `<FE>` `npm install --save-exact next-intl@4.14.9`. Confirm `package.json` shows `"next-intl": "4.14.9"` (no caret) and `package-lock.json` changed.
  - _Requirements: Languages_
- [x] 1.2 Edit `next.config.ts`
  - `import createNextIntlPlugin from "next-intl/plugin"`, `const withNextIntl = createNextIntlPlugin()`, `export default withNextIntl(config)`.
  - Keep `API_URL`, `skipTrailingSlashRedirect` and the `/api/:path*` rewrite exactly as they are.
  - _Requirements: Languages_
- [x] 1.3 Edit `.env.example`
  - Append `NEXT_PUBLIC_SITE_URL=http://localhost:3000` with a one-line comment (absolute base for canonical and `hreflang` URLs).
  - _Requirements: Languages_

## 2. English catalogue and i18n core

- [x] 2.1 Create `messages/en.json`
  - Namespaces and keys exactly as in design.md "Catalogue": `Meta` (title "DEP by Wertec", description), `Common` (skipToContent, menu, closeMenu, language), `Nav` (main, explore, forLearners, forParents, forExperts, forOrganisations, pricing, signIn, joinDep), `Footer` (label, brandBlurb, copyright with `{year}`, column titles Explore, Join, Trust, About and their links, utility links), `Errors` (notFound, serverError, noAccess using the text table in design.md), `Dep` (orbits, orbitsToLevel, nextLevel, topLevel, you, achievedTimes plural, levelAria, avatarAria, progressAria, `levels.{starter,learner,builder,practitioner,specialist,industryReady}.{name,rule}`, `bands.{ages5to7,ages8to10,ages11to13,ages14to16,little,junior,standard}`).
  - Footer and nav wording comes from "Standard Public Header" and "Universal Footer Elements" in `docs/dep_screen_specifications.md`.
  - Use the typographic apostrophe (U+2019). No em or en dashes. `Errors.notFound` eyebrow is "Page not found" in sentence case (CSS upper-cases it).
  - _Requirements: Languages, Shell, Errors_
- [x] 2.2 Create `src/i18n/routing.ts`
  - `defineRouting({ locales: ["en","ur","fr","de"], defaultLocale: "en" })`.
  - Export `LOCALE_META` (`dir`, `nativeName`, `intlTag` per locale, as in the design table) and `type Locale`.
  - _Requirements: Languages_
- [x] 2.3 Create `src/i18n/navigation.ts`, `src/i18n/request.ts`, `src/i18n/metadata.ts`
  - `navigation.ts`: `createNavigation(routing)` exporting `Link, redirect, usePathname, useRouter, getPathname`.
  - `request.ts`: `getRequestConfig`; locale from `next/root-params` (`rootParams.locale()`), validate with `hasLocale`, else `notFound()`; load `../../messages/${locale}.json`; set `timeZone: "Asia/Karachi"`.
  - `metadata.ts`: `localeAlternates(locale, path)` returning `{ canonical, languages }` including `x-default`.
  - _Requirements: Languages_
- [x] 2.4 Create `src/proxy.ts`
  - `createMiddleware(routing)` default export; `config.matcher = "/((?!api|trpc|_next|_vercel|.*\\..*).*)"`.
  - _Requirements: Languages_
- [x] 2.5 Create `src/types/next-intl.d.ts`
  - Augment `next-intl` `AppConfig` with `Locale` (from `routing.locales`) and `Messages` (`typeof` the English JSON).
  - _Requirements: Languages_

## 3. Other catalogues and the guard test

- [x] 3.1 Create `messages/ur.json` (Urdu draft; same keys and placeholders as `en.json`; Latin digits; no Arabic-script punctuation rules beyond normal Urdu usage; keep "DEP", "Wertec", "Orbits" in Latin script)
- [x] 3.2 Create `messages/fr.json` (French draft, same rules)
- [x] 3.3 Create `messages/de.json` (German draft, same rules)
  - Coaching voice in all three: warm, "you" form (French "vous", German "Sie"), short sentences, no blame.
  - _Requirements: Languages_
- [x] 3.4 Create `src/i18n/messages.test.ts`
  - Imports the four JSON files. For `ur`, `fr`, `de`: flattened key set equals `en`; each value has the same ICU placeholder names as the `en` value; no value contains U+2014 or U+2013. Also check `en` for the dashes.
  - Test names state what failed (missing key, placeholder mismatch, dash).
  - _Requirements: Languages_

## 4. Styles

- [x] 4.1 Create `src/styles/tokens.css` and `src/styles/base.css`
  - `tokens.css`: Appendix A of `.kiro/steering/DEP_Front_end_Design_System_and_checklist.md` copied verbatim (light under `:root, [data-theme="light"]`, dark under `[data-theme="dark"]`, spacing, radii including `--Full`, shadows including `--shadow`). Replace the three font-family tokens with the loaded-font-first stacks from design.md; add `html[lang="ur"]` overrides for `--font-sans`, `--font-kids`, `--track: 0`, `--lh: 1.3`; defaults `--track: 1`, `--lh: 1` on `:root`.
  - `base.css`: reset, `body` in body style on `--ground`/`--ink`, underlined ink links (600 weight), global `:focus-visible` (2px `--focus`, 2px offset), `.skip-link`, `.visually-hidden`, `.icon-dir` (mirrors under `[dir="rtl"]`), type scale classes `.t-display` to `.t-kids-label` using `calc(<px> * var(--lh, 1))` and `calc(<em> * var(--track, 1))`, headings `hyphens: auto; overflow-wrap: break-word`, `display` and `h1` clamp sizes from design.md.
  - _Requirements: Tokens, Languages_
- [x] 4.2 Create `src/styles/components.css`
  - Appendix B of the steering file, without the Google Fonts `@import`. Apply the design.md changes: logical properties, `--track` and `--lh`, buttons grow with `min-height: 44px` and block padding, badges may wrap, `.dep-kids__scatter` at `inset-block-start: 0; inset-inline-end: 0` and mirrored under `[dir="rtl"]`, `.dep-lb__orbits` `text-align: end`. Keep every class name unchanged.
  - Kids roots (`.dep-kids`, `.dep-kcard`, `.dep-sticker`) need no extra CSS to stay light: the components set `data-theme="light"` on their root, and the `[data-theme="light"]` token block re-resolves there.
  - _Requirements: Tokens, Components_
- [x] 4.3 Create `src/styles/legacy.css`
  - Every rule from the current `src/app/globals.css`, each prefixed `.legacy`, rewritten with tokens using the mapping in design.md. `.legacy` itself: `display: grid; place-items: center; min-height: 60vh; padding: var(--space-7) var(--space-4)`. Headings use the h2 style. No bare `main`, `button`, `input`, `a` rules outside `.legacy`.
  - Do not delete `globals.css` yet (task 8.5).
  - _Requirements: Gates, Tokens_

## 5. Helpers

- [x] 5.1 Create `src/lib/cx.ts` (joins truthy class names)
- [x] 5.2 Create `src/lib/routes.ts`
  - One typed `ROUTES` object with every path in the design.md route table. Comment that `join` points to `/sign-up` until Phase 2.
  - _Requirements: Shell_
- [x] 5.3 Edit `src/lib/api.ts`
  - In `post()`, add header `Accept-Language` set to `document.documentElement.lang` when `typeof document !== "undefined"` and the value is non-empty. Change nothing else.
  - _Requirements: Languages_

## 6. DEP components (`src/components/dep/`)

Props are exactly those in the steering file's `index.d.ts`. Behaviour follows each component's guidelines there. Server-compatible; use `useTranslations("Dep")` only where design.md says the component owns text.

- [x] 6.1 `constants.ts`: `LEVELS` (n, key, ruleKey) and `KID_BANDS` (tone, shape, key); types `KidsTone`, `KidsBand`.
- [x] 6.2 `Button.tsx`, `Badge.tsx` (verified tick), `Card.tsx`, `ProgressBar.tsx` (accessible label, locale-formatted percent)
  - `Button`: `href` starting with `/` uses `Link` from `@/i18n/navigation`; other `href` renders `<a>`; otherwise a real `<button>` with default `type="button"`.
  - _Requirements: Components_
- [x] 6.3 `LevelRing.tsx` (level 6 full ring and top-level text), `StreakBadge.tsx` (count only above 1; grey flame when `active={false}`), `Avatar.tsx` (keep the exact `hashSeed` and six shapes), `LeaderboardRow.tsx` (never a link; `you` marks the row and adds the translated "(you)")
  - _Requirements: Components_
- [x] 6.4 `KidsPanel.tsx`, `KidsCard.tsx`, `KidsSticker.tsx`
  - Each root element carries `data-theme="light"`. `KidsPanel` keeps the `scatter` prop (default on).
  - _Requirements: Components, Tokens_
- [x] 6.5 `index.ts` barrel exporting the 11 components, `LEVELS`, `KID_BANDS` and the prop types (after 6.1 to 6.4)

## 7. Public shell (`src/components/shell/`)

- [x] 7.1 `icons.tsx` (menu, close, globe, chevron: inline stroke SVG, 2px, round caps, `currentColor`, `aria-hidden`) and `useDisclosure.ts` (toggle; Escape closes and returns focus to the trigger; closes on outside click, link click and pathname change)
- [x] 7.2 `Logo.tsx` (text stand-in per design.md: link to home, "DEP" Public Sans 800 on `--ink`, "by Wertec" in `--ink-muted`), `LanguageSwitcher.tsx` (client; trigger shows globe and native name; list of `Link`s with `lang`, `hrefLang`, `aria-current="true"` on the active locale), `NavMenu.tsx` (client; toggle button with `aria-expanded` and `aria-controls="site-menu"`; `aria-current="page"` and bolder weight on the active link)
- [x] 7.3 `SiteHeader.tsx` (server; `Logo`, `div#site-menu` with labelled `nav` of six links plus Sign in and the language switcher, Join DEP as the single primary `Button`, menu toggle) and `SiteFooter.tsx` (server; blurb, four columns each under an `h2`, copyright line with `new Date().getFullYear()`, utility row; order and wording from the screen spec)
- [x] 7.4 `ErrorState.tsx` (eyebrow in label style, title, body, actions slot)
- [x] 7.5 Create `src/styles/shell.css`
  - Header, menu panel (inline row at 1100px and wider, dropdown below; closed state `display: none` on narrow screens), language switcher, footer, skip link position, `ErrorState`, 404 search form. 44px targets, logical properties, `--track`/`--lh`.
  - Write it together with 7.1 to 7.4 so class names match.
  - _Requirements: Shell, Errors_

## 8. App structure

- [x] 8.1 Move the existing pages with `git mv` into `src/app/[locale]/(legacy)/`
  - `src/app/page.tsx`, `src/app/dashboard`, `src/app/sign-in`, `src/app/sign-up` (includes `page.test.tsx` and `OrganizationSignUpForm.test.tsx`). No content edits.
  - _Requirements: Gates_
- [x] 8.2 Create `src/app/[locale]/(legacy)/layout.tsx` (wraps children in `<div className="legacy">`)
- [x] 8.3 Create `src/app/[locale]/layout.tsx`
  - Root layout per design.md: `hasLocale` check, `generateStaticParams`, `revalidate = 86400`, `generateMetadata` (translated title and description, `metadataBase` from `NEXT_PUBLIC_SITE_URL`), `<html lang dir suppressHydrationWarning className>` with the three `next/font/google` fonts (Noto Naskh Arabic with `preload: false`, `subsets: ["arabic"]`), theme script in `<head>`, imports of the five style files in order (tokens, base, components, shell, legacy), `NextIntlClientProvider`, skip link, `SiteHeader`, `<main id="main" tabIndex={-1}>`, `SiteFooter`.
  - _Requirements: Tokens, Languages, Shell_
- [x] 8.4 Create the error pages
  - `[locale]/not-found.tsx`, `[locale]/[...rest]/page.tsx` (calls `notFound()`), `[locale]/error.tsx` (client, `reset` button), `[locale]/no-access/page.tsx` (`robots: noindex`), `src/app/global-error.tsx` (own `<html>`, imports styles, language from first URL segment with `en` fallback, `createTranslator` on `Errors.serverError`).
  - 404 search is a `GET` form to `/{locale}/search` with `role="search"`.
  - _Requirements: Errors_
- [x] 8.5 Delete `src/app/layout.tsx` and `src/app/globals.css`; delete the `.next` folder so stale generated types are rebuilt
  - Gate: nothing else may import `globals.css`.
  - _Requirements: Gates_
- [x] 8.6 Note on canonical and `hreflang` (no code)
  - The moved pages are not edited, so `localeAlternates()` is not used yet. Until Phase 3 pages call it, `hreflang` alternates come from the `Link` header that the proxy sets (checked in 9.5). This is a deliberate gap against the "canonical" half of the requirement for the legacy pages only; record it in the commit notes.
  - _Requirements: Languages_

## 9. Verification

- [x] 9.1 `<FE>` `npm run typecheck` passes
- [x] 9.2 `<FE>` `npm test` passes: the two existing test files plus `messages.test.ts`
  - `git diff -M --name-status HEAD -- frontend/src/app` shows the two test files as pure renames (R100).
- [x] 9.3 `<FE>` `npm run build` passes (needs network once for fonts)
- [x] 9.4 Token parity: one-off script in `$env:TEMP` (not committed) parses Appendix A from the steering file and confirms every token in `tokens.css` has the identical value in light and dark
- [x] 9.5 Serve and probe: `<FE>` `npm run start` as a background process, then check with `curl.exe -si`:
  - `/en`, `/ur`, `/fr`, `/de` return 200 with the right `<html lang dir>` (`ur` is `rtl`) and a `Link` header with `hreflang` alternates
  - `/sign-in` redirects to a locale-prefixed URL
  - `/en/does-not-exist` and `/de/does-not-exist` return 404 with that language's heading
  - `/en/no-access` returns 200 with `noindex`
  - `/api/v1/health/` (any `/api` path) is not redirected to a locale
  - Stop the process afterwards.
- [x] 9.6 Static checks
  - Search `src/styles` for physical direction properties and fix any.
  - Search `.next` output and `src` for `fonts.googleapis.com` and `fonts.gstatic.com` (expect none).
- [x] 9.7 `get_diagnostics` on every new and edited file: no errors
- [x] 9.8 Hand over the manual checklist to the user (cannot be done here): dark theme, Urdu layout and fonts, German at 360px and at 1100px, mobile menu by keyboard and screen reader, language switcher, 404/500/no-access in all four languages, legacy pages' new look
  - _Requirements: all_

## 10. Close-out

- [x] 10.1 Tick every task above and set the status line to Complete
- [x] 10.2 Ask the user: "Should I update any steering files or context documents to reflect what was built?" and "Would you like me to convert the add-a-language and add-a-component patterns into reusable Skills?"
- [x] 10.3 Commit (only after 9.1 to 9.7 pass)
  - Stage by explicit path only: files created or changed under `frontend/` (include `package.json`, `package-lock.json`) and `.kiro/specs/dep-screens-01-foundation/`. Do not stage `.kiro/specs/catalog-course-module-models/*`, `.kiro/steering/DEP_Front_end_Design_System_and_checklist.md` or `docs/dep_screen_specifications.md` (they were changed outside this work).
  - Message: `feat(frontend): add DEP design system, multilingual routing and public shell` (branch `dev` has no ticket ID). Do not push.

## Follow-ups (not part of this phase)

- Add logo files (SVG preferred, with a separable wordmark colour for dark theme) and swap `Logo.tsx`.
- Native-speaker review of `ur`, `fr`, `de` and of the error-page wording.
- Phase 2 spec: identity, new roles with RBAC/ABAC attributes, seed users per role, sign-in, onboarding doors, settings and role switching.
