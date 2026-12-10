# ADR-0003: Flag problem rows instead of deleting them

- **Date:** 2026-12-01 (recorded 2026-12-09)
- **Status:** Accepted

## Context

Profiling showed several kinds of unusual rows: cancellations, stock adjustments, free items,
non-product lines and rows without a customer. Some are errors, but most are real events the
business questions need (for example BQ-4 is about cancellations).

## Decision

Delete only rows that are clearly wrong: exact duplicates and negative prices. Keep every
other row and add a boolean flag (`is_cancellation`, `is_adjustment`, `is_free_item`,
`is_product`). Rows without a customer keep a NULL customer id.

## Alternatives considered

- **Delete every anomaly.** Simple, but it would remove the data needed for BQ-4 and hide
  how much was removed.
- **Move anomalies to separate tables.** Keeps the main table clean but splits one fact
  into several places.

## Consequences

- The analysis decides what to include, and `sql/00_views.sql` is the single place where
  that choice is made.
- Each rule has a before/after count, so the treatment is auditable.
- Every query must use the views, or it may count cancellations as sales.
