# Phase 41: dark theme

Gates auto-approved per the standing instruction "continue and auto approve requirements design and tasks".

## Requirements
1. Each user picks Light, Dark or "Same as device" under Account & Security, Display and alerts.
2. The choice applies at once, is saved on the account and follows the user at next sign-in.
3. Every workstation is readable in dark; printing stays light.

## Design
`preferences.theme` (validated server side), `frontend/src/theme.js` toggles `html.dark`, overrides in `frontend/src/dark.css` under `@media screen`. No migration.

## Tasks
- [x] Preference and test
- [x] Theme switch and dark styles
- [x] Screenshot check
