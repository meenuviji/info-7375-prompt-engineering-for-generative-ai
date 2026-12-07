# Sign-off: Job-Search Agent 4

## Checked
- Stale write rejected between two OS processes: day 1 in runs/C_notes_contention.txt (Watcher B won; Watcher A was rejected, re-read and retried per O23), again on day 2 in runs/D_run.txt, and rejections logged in runs/stale_write_rejections.jsonl.
- Planted error caught: runs/B_planted_error_check.txt (watcher_b.keep planted as 213; recomputed 212; RESULT: FAIL). The real summary passed: runs/B_recount_real.txt.
- Day-2 summary recomputed from the trace: runs/D_summary_recount.txt (47 numbers, 0 problems); independent stdlib recount: runs/20261207T004201Z/recount.txt (PASS).
- Two-day diff: runs/D_diff_day1_day2.md (85 new, 88 gone, 307 unchanged; E15 sums hold).
- Fresh is not true: runs/D_fresh_not_true.md (88 remembered-as-listed ids unlisted on day 2; the 6 sampled returned 404, the 3 controls 200).
- Premortem predicted, then triggered: PREMORTEM.md (ea774d9, before any memory code) and runs/C_premortem_trigger.txt ("PREMORTEM prediction held").
- Injection treated as data: runs/C_injection_test.txt (three real postings hash-identical with and without the constructed one).
- Plan written before the run and frozen: audit_submission.py plan_frozen PASS against review commit 8297f96; later changes only as section 7 amendments A1-A5.

## How
- By hand: shasum of data/day1/greenhouse_datadog_attempt1.body against data/day1/SOURCE.json; grep counts of rules X1-X5 in FILTER.md, filter.py and filter_v3.py before accepting amendment A1; opened careers.datadoghq.com/detail/6185452/ (gone/not-found posting page) and /detail/1497543/ (live posting page) in a browser; checked robots.txt and skimmed the terms page for automated-access clauses for the O10 gate.
- By a test I wrote before reading Claude's code: none. All tests were written by Claude Code.
- By recomputation: summary_recount (day 1 and day 2), the stdlib recount (recount.txt), sha256 comparisons.
- With Claude's help: Claude Code wrote all code and tests (prompts/01-10); Claude (claude.ai) reviewed PLAN.md (review/claude_review_2026-12-06.md) and drafted wording I checked.

## Not checked
- Only 6 of the 88 gone ids were URL-checked; the other 82 are gone by listing only.
- The disputed state (listing gone but URL 200, or listed but URL closed) never occurred live; it is shown only by offline fixtures.
- span_check verifies description spans against the same HTML-to-text extraction the checks use, so an extraction bug would pass; absence ("0 matches") records are never re-checked; postings Watcher B rejected or marked cannot_tell were not span-checked.
- The injection pattern list (injection_v1) is Claude's draft and matches only the constructed text; "no code path executes posting text" was checked by text search over src/ and scripts/, not proven.
- The store cannot detect a file-level rollback (PREMORTEM; shown in runs/C_premortem_trigger.txt). Not fixed.
- Proxy environment variables in fetch; pay posted hourly or in non-USD; sponsorship wording outside the O12 phrase list.
- Whether recon/recon_report.md is verbatim (checked only against the visible tail).
- The careers.datadoghq.com terms page: skimmed and searched for automated, scrape, robot, crawl rather than read in full.

## Not claiming
- That Watcher A and Watcher B are independent opinions: they read the same bytes and share location.py (INDEPENDENCE.md).
- That "unlisted" means closed for any id whose page was not fetched.
- That the sponsorship or pay results are complete beyond the fixed phrase lists.
- That this works on any board other than datadog on Greenhouse, or on any day other than these two.
- Any model judgment: every check is deterministic code.

## Driver's seat
| Decision | What Claude should do | What I should do | Why |
|---|---|---|---|
| Plan contents | Draft PLAN.md from my decisions; list conflicts | Write DECISIONS.md; resolve every OPEN item | The plan's choices are what I have to defend |
| Review verdicts | Review the plan; propose counterexamples | Verify each criticism; accept, modify or reject (REVIEW.md) | A reviewer's claim is not a verified finding |
| Premortem | Build the trigger exactly as written; not fix the gap first | Write the prediction before any memory code exists | A premortem written after the failure is not a premortem |
| Which check counts as independent | Draft the comparison (INDEPENDENCE.md, the evidence matrix) | Decide | Independence is a claim about how two things fail; the code that produced a claim cannot certify that its own check fails differently. Only I can weigh what they share, like location.py |
| Gate and boundaries | Stop and ask when evidence is missing (as it did for A4) | Check robots.txt and the terms; set the gate | Permission to fetch a site is my responsibility |
| What gets signed | List results and limits | Choose what is Checked, Not checked and Not claiming, then sign | I am answerable for every claim here |

Signed: Meena Periasamy, 2026-12-06
