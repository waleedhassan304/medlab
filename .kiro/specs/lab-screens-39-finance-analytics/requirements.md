# Phase 39: finance and analytics

Gates auto-approved per the standing instruction "continue and auto approve requirements design and tasks". No payment gateway, no SMS.

## Requirements
1. Test profit counts bill-level discounts, refunds and corporate discounts (scaled to the invoice net).
2. Consolidated P&L subtracts test cost and shows agent commission, expenses and net profit; bad dates give 400.
3. Trends and daybook: totals against the previous period, daily chart, money by method, transaction list and CSV export.
4. Finance role gets analytics, test profit and dues collection.
5. A wrongly entered expense can be deleted, with an audit entry.

## Design
`FinanceReportView` in core/views_labadmin.py, FinanceAnalytics.jsx. No migration.

## Tasks
- [x] API and tests (apps.finance.test_finance_report)
- [x] UI
