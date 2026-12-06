---
inclusion: manual
---

# Skill: Token / Points Management

## When to Use

When working with token or points systems: token types, balances, funding, allocation, reward catalog, or redemption.

## Key Patterns

### Organization-Scoped Token Types

Each organization defines its own token/point types. All token operations must be org-scoped.

### Funding Flow

Funding goes through payment provider (e.g., Stripe) checkout → webhook confirmation → balance credit.

### Allocation

Per-user allocation must respect org token balance. Validate available balance before allocating.

### Redemption

Redemption must validate catalog item availability and user balance before processing.

## Rules

- All token operations must be org-scoped
- Funding requires webhook confirmation — never credit balance without confirmed payment
- Use idempotency checks for all financial token operations
- Token types are org-specific — each org defines its own
- Per-user allocation must respect org balance limits
- Redemption must validate availability and balance atomically
