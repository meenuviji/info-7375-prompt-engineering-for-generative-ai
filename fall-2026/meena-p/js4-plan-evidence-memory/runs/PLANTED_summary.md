PLANTED ERROR: constructed to test summary_recount; watcher_b.keep changed from 212 to 213
# Summary: offline day-one checks (Watchers A and B, content checks, span check)

Written by scripts/run_day1_checks.py from its own counters. scripts/summary_recount.py
recomputes every number below from the files under Sources. No network was used.
Watcher A runs filter_v3 (PLAN amendment A1). Watcher B runs rubric_B.md version one.
The content checks ran only on postings kept by A or B (O15).

## Sources

- raw: data/day1/greenhouse_datadog_attempt1.body
- filter_A: runs/B_day1_filter_A.csv
- rubric_B: runs/B_day1_rubric_B.csv
- checks: runs/B_day1_checks.jsonl
- trace: runs/B_day1_trace.jsonl
- diff: none (no day-two fetch yet)
- provenance: 20261110T203921572430Z (JS2 ledger 2026-11-10T20:39:24+00:00), sha256 1d3803ae16c8a672382639a6fd658a6f543680fbf540d9b563b21e179e914d95, label seeded_js2_raw
- run: B_day1_1fc63b4d

## Numbers

- `postings.total`: 395
- `watcher_a.rows`: 395
- `watcher_a.KEPT`: 0
- `watcher_a.REJECTED`: 395
- `watcher_a.CANNOT_TELL`: 0
- `watcher_b.rows`: 395
- `watcher_b.keep`: 213
- `watcher_b.reject`: 179
- `watcher_b.cannot_tell`: 4
- `kept_by_a_or_b`: 212
- `checks.rows`: 1060
- `checks.location.postings`: 212
- `checks.location.US`: 212
- `checks.location.NON_US`: 0
- `checks.location.AMBIGUOUS`: 0
- `checks.sponsorship.postings`: 212
- `checks.sponsorship.no_sponsorship`: 0
- `checks.sponsorship.sponsorship_available`: 0
- `checks.sponsorship.not_stated`: 212
- `checks.sponsorship.Not_checked`: 0
- `checks.pay.postings`: 212
- `checks.pay.pay_stated`: 212
- `checks.pay.not_stated`: 0
- `checks.pay.Not_checked`: 0
- `checks.span_check.postings`: 212
- `checks.span_check.pass`: 424
- `checks.span_check.fail`: 0
- `trace.events`: 8
- `trace.stops`: 0
