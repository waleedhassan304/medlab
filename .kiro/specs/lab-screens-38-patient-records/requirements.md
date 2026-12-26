# Phase 38: patient records view

Gates auto-approved per the standing instruction "continue and auto approve requirements design and tasks".

## Requirements
1. Front desk opens only the server's signed PDF, for released orders. The browser-built report (fixed signature, hash and QR text) is removed.
2. Empty results show as pending, never NORMAL. Receptionists get no values or flags until release.
3. Patient directory searches the server, not only the loaded page.
4. History always belongs to the selected patient and reloads on opening the tab.
5. Rejected tubes are labelled without results; aliquots are hidden.

## Design
DiagnosticOrderSerializer.to_representation redacts for RECEPTIONIST. The rest is FrontDeskWorkstation.jsx. No migration.

## Tasks
- [x] Serializer and test
- [x] UI
