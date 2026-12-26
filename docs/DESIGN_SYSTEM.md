# MedLab LIMS design specification

Style: **minimal, futuristic, glass.** A calm clinical tool first: staff read results, money and patient details all day, so legibility beats decoration everywhere.

## 1. Principles

1. **Content first.** Surfaces recede; numbers, names and flags stay high-contrast. No decorative imagery inside workstations.
2. **One light, many panes.** A single soft aurora background sits behind the app. Every card is a frosted pane over it, so depth comes from blur and light, not heavy shadows.
3. **Few colours, used for meaning.** Neutral glass for structure. Teal-cyan is the one brand accent (navigation, primary action). Rose = critical/error, amber = warning/abnormal, emerald = done/normal. Existing role colours on buttons stay.
4. **Futuristic through detail, not noise.** Fine 1px light borders, an inner top highlight, a faint grid on the background, a soft accent glow on the active item and primary buttons, tabular numerals.
5. **Calm motion.** 150–200 ms ease-out on hover and focus only. Nothing animates on its own except loading indicators.

## 2. Tokens

| Token | Value | Use |
|---|---|---|
| `--bg-base` | `#eef3f8` | Page base under the aurora |
| `--background` | Neutral `#eef1f5` with a soft white light top-left and a faint slate shade bottom-right. No colour in the background; teal is only for accents | Behind every pane |
| `--grid` | 1px lines `rgba(15,23,42,0.035)` every 32px | Background texture |
| `--glass` | `rgba(255,255,255,0.5)` plus `--sheen` (diagonal white gradient 0.6 to 0.12) | Cards, header, menus |
| `--glass-strong` | `rgba(255,255,255,0.86)` | Modals, dialogs, dropdowns |
| `--glass-soft` | `rgba(248,250,252,0.55)` | Table headers, sub-panels (`bg-slate-50`) |
| `--glass-border` | `rgba(255,255,255,0.7)` outer, `rgba(15,23,42,0.08)` hairline | Pane edges |
| `--highlight` | `inset 0 1px 0 rgba(255,255,255,0.8)` | Top edge light |
| `--shadow` | `0 8px 32px -12px rgba(15,23,42,0.18)` | Pane lift |
| `--blur` | `blur(18px) saturate(160%)` | Panes |
| `--nav-glass` | `rgba(10,18,32,0.78)` | Sidebar (dark glass) |
| `--accent` | `linear-gradient(135deg,#14b8a6,#06b6d4)` | Active nav, brand mark |
| `--accent-glow` | `0 6px 20px -6px rgba(6,182,212,0.55)` | Active nav, primary buttons |
| Radius | 14px cards, 10px controls, 999px badges | |
| Type | System UI stack (Inter / Segoe UI / Roboto), `font-variant-numeric: tabular-nums`, labels uppercase with 0.04em tracking | |
| Numbers | Stat values 1.65rem weight 700, solid near-black (semantic colours kept). Money, codes and table figures use the UI font with tabular numerals at weight 600; no monospace face | |

## 3. Components

- **Shell.** Dark glass sidebar (left), translucent glass header with a hairline bottom edge, content scrolls over the aurora. Brand mark uses the accent gradient.
- **Side navigation.** Text items on dark glass. Active item: accent gradient, white text, accent glow. Hover: 6% white wash.
- **Card / pane.** `--glass` + `--sheen` + blur + light border + top highlight + soft shadow, radius 14px. Padding unchanged.
- **Stat tile** (`p-4` pane). Thin cyan light line on the top edge, 2px lift on hover. Neutral numbers use a dark-to-cyan gradient; semantic colours (rose, amber, emerald) stay solid.
- **Section title.** Short accent bar before the title.
- **Status pill.** Fully rounded.
- **Coloured button.** Glossy top-left sheen and a glow in the button's own colour.
- **One accent family across roles.** Decorative purple, indigo, blue and sky (buttons, text, tints, borders, the patient banner) render as teal to cyan. Every role's primary buttons are teal. Emerald, amber and rose are kept only for meaning (done, warning, critical).
- **Tinted surfaces.** `bg-*-50` and `bg-*-100` render as translucent tints of their colour, so they read as glass.
- **Status cells.** Active/Inactive, Expired and Low stock show as soft pills. Pills never wrap.
- **Rows.** Table cells inside panes get 0.7rem vertical padding.
- **Charts.** Teal and deep cyan for money in, rose for money out.
- **Table.** No vertical rules. Header row on `--glass-soft`, uppercase small labels. Row dividers at 6% slate. Row hover: 40% white wash.
- **Inputs.** 70% white glass, hairline border, 10px radius. Focus: 2px accent ring at 35% alpha, no layout shift.
- **Buttons.** Primary keeps its role colour, gains a soft glow and a 1px lift on hover. Ghost buttons become glass.
- **Badges and notices.** Keep semantic colours. Notices become tinted glass with a coloured hairline.
- **Modals.** Backdrop `rgba(15,23,42,0.45)` with blur; dialog on `--glass-strong`.
- **Account menu.** `--glass-strong` dropdown, same pane rules.
- **Charts.** Unchanged colours; they sit on panes.

## 4. Accessibility and fallbacks

- Body text contrast stays at or above WCAG AA (≥ 4.5:1). Glass is never below 60% white under dark text.
- `prefers-reduced-transparency: reduce` and browsers without `backdrop-filter`: panes become solid white (`#fff`), the sidebar solid `#0f172a`.
- `prefers-reduced-motion: reduce`: no transitions or lift.
- Visible focus on every interactive element (`:focus-visible` accent ring).
- Print: plain white, no blur, no background.

## 5. Implementation

The workstations already share a small set of Tailwind classes for surfaces (`bg-white`, `bg-slate-50`, `border-slate-200`, `shadow-sm`, `rounded-xl/2xl`). The theme is a **global layer in `frontend/src/index.css`** that redefines those surface classes and adds shell rules, so all 20+ screens change consistently without editing each one. Only the shell (`App.jsx`), side navigation (`SideNav.jsx`), account menu and the sign-in background get class edits.

Blur is applied only to panes (`rounded-xl` / `rounded-2xl` surfaces), the header, sidebar and menus, never to rows or inputs, to keep scrolling smooth.

Out of scope: per-screen layout changes, new components, dark mode for workstations.

## Dark theme

Users choose Light (default), Dark or Same as this device under Account & Security. `theme.js` toggles `html.dark`; all overrides live in `frontend/src/dark.css`, screen only, so print stays light. Base `#0a101d`, panes `rgba(30,41,59,0.55)`, text `#f1f5f9` to `#8391a7`, accent `#5eead4`; emerald, amber and rose are lightened for contrast. A new light-only utility class needs a matching rule in `dark.css`.
