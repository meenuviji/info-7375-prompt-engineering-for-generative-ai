First, save this entire prompt, verbatim, to prompts/07_checks.md. Then do the task.

Read PLAN.md (sections 1-6 are frozen; section 7 amendments override them where they conflict; do not edit PLAN.md), REVIEW.md including its follow-up decisions, DECISIONS.md, src/, config/run.json, and src/store.py. No network calls in this step: every network-facing function takes an injectable transport so it can be tested offline. Do not run any git commands.

1. URL fetch with redirects (src/fetch_url.py): GET only, no credentials, timeout from config/run.json. Follow redirects manually, up to 5 hops. Check the allow-list on every hop: a hop to a host not in config/run.json stops with POLICY_DENIED and url_status not_checked. Record the full redirect chain, the final URL, the final status, the response Date header, and the request time.

2. Checks (src/checks.py), all deterministic:
- liveness_listing: listed/unlisted from the listing body.
- url_status, exactly per REVIEW.md follow-up 3: open, closed, or not_checked with its reason code. Use a marker phrase list in config/markers_v1.json.
- derived status, first match wins: disputed, then gone, then live.
- new_check: absent from every earlier memory version.
- span_check: raw_text[start:end] == quote against the raw bytes.
- location: reuse src/location.py.
- sponsorship: the O12 phrase list, with spans; for absence, record the field scanned, its length, the phrase-list version, and 0 matches.
- pay: O13, with spans.
- summary_recount: recompute every number in a summary file from its trace, checks, and diff files, and FAIL listing each mismatch as claim value vs recomputed value.

3. Watcher A filter per amendment A1. Watcher B (rubric_B.md v1 plus src/watcher_b.py) per O8 and follow-up 4: reject if any constraint fails with span evidence; otherwise cannot_tell if any constraint is Not checked; otherwise keep.

4. Run offline on day 1, and tee every output to runs/B_*: Watcher A and Watcher B over data/day1/; then span_check, location, sponsorship, and pay over the postings kept by A or B. Write the results to runs/B_day1_checks.jsonl, and report counts per check and result.

5. Planted error: write a real summary of step 4 to runs/B_summary_day1.md, then copy it to runs/PLANTED_summary.md with exactly one number changed. Its first line must read "PLANTED ERROR: constructed to test summary_recount; <field> changed from <real> to <planted>". Run summary_recount on both files, teeing to runs/B_recount_real.txt (must PASS) and runs/B_planted_error_check.txt (must FAIL, naming that field and both values).

6. EVIDENCE_MATRIX.md: one row per claim (live by listing, url_status, derived status, new, location/remote, sponsorship, pay, summary counts, and Watcher B decision). Columns: claim | produced by | check | failure it catches | why it fails differently from the producer | run? (a runs/ path or "not run yet"). Mark every "why it fails differently" cell "DRAFT: Meena to verify". State in the Watcher B row that location, sponsorship, and pay are not independent of Watcher B (R4); only span_check and summary_recount are.

7. Offline tests with fixtures: each url_status case; a redirect to a host not on the allow-list; a redirect to a search page (closed); 403 gives not_checked; listed+closed and unlisted+open give disputed; a span offset mismatch; the three Watcher B precedence cases; summary_recount PASS and FAIL.

Run the full suite and tee it to runs/B_tests.txt. Show all outputs in full, then report the counts and any place you had to interpret the plan.
