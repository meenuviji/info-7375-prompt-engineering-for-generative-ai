First, save this entire prompt, verbatim, to prompts/09_day2_run.md. Then do the task.

Read PLAN.md (sections 1-6 frozen; section 7 amendments A1-A4 override them where they conflict, and A4 is my O10 gate decision; do not edit PLAN.md), REVIEW.md including its follow-up decisions, DECISIONS.md, config/run.json, and src/. This is the only step with network access. Use only the allow-listed hosts through src/policy.py, src/fetch.py and src/fetch_url.py; enforce every limit in config/run.json; never log in, apply, email, or message. Do not change src/store.py. Do not run any git commands.

Use one run_id, the UTC start time (YYYYMMDDTHHMMSSZ), and write everything for this run under runs/<run_id>/.

1. Step 2: fetch the datadog listing from boards-api.greenhouse.io. Save it as runs/<run_id>/raw/greenhouse_datadog_attempt1.body (A2). Record the url, http_status, response Date header, request time UTC, sha256 and bytes in runs/<run_id>/fetch.jsonl. Validate it (Greenhouse meta.total == len(jobs)). If the listing fails, stop as PLAN §4 says, with no memory v2. A 429 on the listing gets at most one retry after waiting Retry-After (at most 30 s), with the wait recorded as the change. Never retry identically.

2. Steps 3-4: Watcher A (per A1, reading only src/FILTER.md, SHA verified per A3) and Watcher B (rubric_B.md v1) over the day-2 body.

3. Step 5a: liveness_listing for every id in memory v1 ∪ day 2. Then build the URL sample exactly per O32 and R9: the first 6 ids by sorted id that are listed in v1 and unlisted on day 2, plus the first 3 by sorted id listed on both days as controls; if fewer exist, take all and report N; never backfill. If A4 says disallowed, make no URL GETs and give every sampled id url_status not_checked with GATE_DISALLOWED. Otherwise GET each sampled absolute_url through fetch_url (redirects followed manually, allow-list checked on every hop, no retries for URL GETs), and set url_status per REVIEW follow-up 3.

4. Steps 5b-5e: new, location, sponsorship and pay checks per PLAN on the postings kept by A or B, with span_check.

5. Step 6: write memory v2 by compare-and-swap from v1, with every day-2 fact sourced as kind "fetched", this run_id, the request time and the Date header. Then steps 7A/7B: write the day-2 notes from Watcher A and Watcher B as two processes, exactly as scripts/run_notes_contention.py does, through the store.

6. Step 8: runs/<run_id>/diff.json plus runs/D_diff_day1_day2.md. Its first lines say: "Nov 10 JS2 capture, seeded into JS4 (v1, ledger 2026-11-10T20:39:24+00:00) vs Dec 6 live fetch (v2, request time <t>, Date header <d>)". Then give counts of new, gone, and unchanged, plus field changes for postings kept by A or B, all computed from memory/versions/v1.json and v2.json.

7. Fresh is not true: runs/D_fresh_not_true.md lists the ids that v1 recorded as listed and that day 2 shows unlisted. For every sampled id, show side by side: listing_status on each day, url_status, final URL, final status, redirect chain, and the derived status. Call out every disputed id (unlisted but URL open, or listed but URL closed).

8. Steps 9-10: the independent recount (runs/<run_id>/recount.txt) and runs/<run_id>/SUMMARY.md. Then run summary_recount on SUMMARY.md, teeing to runs/D_summary_recount.txt; it must PASS.

9. Tee the console output of the whole run to runs/D_run.txt, then run the full offline test suite and tee it to runs/D_tests.txt.

Show all outputs in full, then report: requests used per host against the limits, elapsed seconds against 180, counts of new, gone, unchanged and disputed, the sampled ids with their url_status, and any stop condition that fired.
