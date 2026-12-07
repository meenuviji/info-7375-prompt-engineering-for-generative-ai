# SUMMARY: JS4 day-two run

Every number is under Numbers and is recomputed by scripts/summary_recount.py from the files under Sources. The diff compares listing_status to listing_status (REVIEW R1).

The new, gone and unchanged counts come from memory v1 and v2 (the memory/versions snapshots). Field changes come from the two raw listing files (the seeded day-one body and the fetched day-two body), for postings on both days kept by Watcher A or B; memory does not store titles or descriptions.

## Sources

- raw: runs/20261207T004201Z/raw/greenhouse_datadog_attempt1.body
- filter_A: runs/20261207T004201Z/filter_A.csv
- rubric_B: runs/20261207T004201Z/rubric_B.csv
- checks: runs/20261207T004201Z/checks.jsonl
- trace: runs/20261207T004201Z/trace.jsonl
- diff: runs/20261207T004201Z/diff.json
- note: Nov 10 JS2 capture, seeded into JS4 (v1, ledger 2026-11-10T20:39:24+00:00) vs Dec 6 live fetch (v2, request time 2026-12-07T00:42:01.091826+00:00, Date header Mon, 07 Dec 2026 00:42:01 GMT)
- note: run 20261207T004201Z; gate allowed (A5, the O10 gate record); memory memory/versions/v1.json -> memory/versions/v2.json; recount runs/20261207T004201Z/recount.txt
- note: requests per host (trace request events): boards-api.greenhouse.io 1, careers.datadoghq.com 9; elapsed ms 6245 (trace end event)

## Numbers

- `postings.total`: 392
- `watcher_a.rows`: 392
- `watcher_a.KEPT`: 0
- `watcher_a.REJECTED`: 392
- `watcher_a.CANNOT_TELL`: 0
- `watcher_b.rows`: 392
- `watcher_b.keep`: 213
- `watcher_b.reject`: 175
- `watcher_b.cannot_tell`: 4
- `kept_by_a_or_b`: 213
- `checks.rows`: 2247
- `checks.liveness_listing.postings`: 480
- `checks.liveness_listing.listed`: 392
- `checks.liveness_listing.unlisted`: 88
- `checks.liveness_url.postings`: 9
- `checks.liveness_url.open`: 3
- `checks.liveness_url.closed`: 6
- `checks.liveness_url.not_checked`: 0
- `checks.derived_status.postings`: 480
- `checks.derived_status.live`: 392
- `checks.derived_status.gone`: 88
- `checks.derived_status.disputed`: 0
- `checks.new.postings`: 213
- `checks.new.new`: 38
- `checks.new.seen`: 175
- `checks.location.postings`: 213
- `checks.location.US`: 213
- `checks.location.NON_US`: 0
- `checks.location.AMBIGUOUS`: 0
- `checks.sponsorship.postings`: 213
- `checks.sponsorship.no_sponsorship`: 0
- `checks.sponsorship.sponsorship_available`: 0
- `checks.sponsorship.not_stated`: 213
- `checks.sponsorship.Not_checked`: 0
- `checks.pay.postings`: 213
- `checks.pay.pay_stated`: 213
- `checks.pay.not_stated`: 0
- `checks.pay.Not_checked`: 0
- `checks.span_check.postings`: 213
- `checks.span_check.pass`: 426
- `checks.span_check.fail`: 0
- `diff.new`: 85
- `diff.gone`: 88
- `diff.unchanged`: 307
- `diff.field_changes`: 74
- `trace.events`: 28
- `trace.stops`: 0
