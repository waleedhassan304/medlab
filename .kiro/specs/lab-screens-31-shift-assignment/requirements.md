# Requirements: Phase 31 shift-based assignment

- [x] A new order shows the phlebotomist, technician and pathologist assigned, all on shift
- [x] On shift = published roster covering now, not clocked out
- [x] Within 30 minutes of shift end (or after it), open work moves automatically to the least loaded person on shift with more time
- [x] Shown to front desk (receipt and collection queue), technician worklist, pathologist queue
Assumptions: technicians prefer the roster department matching the order; work stays with its owner if nobody else is on shift, and is retried every 5 minutes; no notification is sent on reassignment.
