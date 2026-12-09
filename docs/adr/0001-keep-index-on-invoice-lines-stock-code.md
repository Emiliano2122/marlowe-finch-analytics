# ADR-0001: Keep an index on `invoice_lines.stock_code`

- **Date:** 2026-12-09
- **Status:** Accepted

## Context

The analytical queries answer business questions over about one million invoice lines.
Two of them (`02` and `12`) aggregate the whole table and take several seconds.
A third query (`13`) looks at one product only. We needed to decide which queries
benefit from an index and whether `idx_lines_stock_code` should stay in the schema.

## Decision

Keep `idx_lines_stock_code` on `invoice_lines (stock_code)`. Do not add indexes aimed
at the whole-table aggregations.

## Evidence

`EXPLAIN (ANALYZE, BUFFERS)` of query `13` before and after creating the index
(see `docs/performance.md` and `docs/explain/`):

- Without index: Parallel Seq Scan, 140.2 ms.
- With index: Bitmap Heap Scan, 43.4 ms (about 3.2 times faster).

Queries `02` and `12` read every row; their plans use sequential scans and no index
could change that.

## Alternatives considered

- **No index.** Simpler schema, but product drill-downs stay about three times slower.
- **Covering or partial index.** Could help more, but adds complexity for a small
  dataset and was not needed to meet the requirement.
- **Raise `work_mem`.** Removes the disk spill of the `COUNT(DISTINCT ...)` sorts but
  changes server settings outside the repository.

## Consequences

- Product-level queries are faster; loading is slightly slower because the index must
  be maintained, which is acceptable for a batch load.
- The two other indexes in `schema.sql` are not backed by evidence yet and should be
  reviewed before the final delivery.
