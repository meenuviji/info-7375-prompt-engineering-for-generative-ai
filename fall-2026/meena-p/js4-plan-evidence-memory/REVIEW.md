# REVIEW.md: my verification of the PLAN.md review

Reviewer: Claude (claude.ai), 2026-12-06. Full text: review/claude_review_2026-12-06.md. Conflicts C1-C6 and gaps G1-G3 were first surfaced by Claude Code while folding my answers (prompts/03_resolve_open.md).

| Item | Decision | How I verified it (what I saw) | What changes in PLAN.md |
|---|---|---|---|
| R1 | Accepted | Read §3 row E12 and the O32 bullet in §5. v1 is built from the Nov 10 listing only, with no URL checks, so a v1 status can only come from listing presence. E12 makes a day-2 posting live only with listing presence and a URL 200. With at most 9 URL GETs and 3 controls, if G postings are gone, 392 - G still-listed postings move from live to not_verified_live with no evidence they closed. | Store listing_status (listed / unlisted) and url_status (open / closed / not_checked) separately for every id in every version. live = listed and url_status not closed; gone = unlisted; disputed = unlisted with URL open, or listed with URL closed. v1 records url_status not_checked for every id. The diff compares listing to listing. |
| R2 | Accepted | §1 step 1's Read column names ../js2-loop-tools-diff/output/ and traces/. A zip of only js4-plan-evidence-memory has neither. | One-time setup copies the day-1 body into data/day1/ with data/day1/SOURCE.json (ledger run id, timestamp, response_sha256), committed. Step 1 reads only data/day1/; E1 and E4 compare against SOURCE.json. |
| R3 | Accepted | §1 has a single step 7, and no §2 edge has A and B writing notes against the same version, so the O23 stale-write path never runs on real notes. | Split step 7 into 7A (Watcher A) and 7B (Watcher B). Both read notes version N and both write; the second write must be rejected and go through O23 (re-read, recompute, one retry). Both attempts are recorded in the trace. |
| R4 | Accepted | O8's three constraints are the same rules as O11, O12 and O13, which are checks 5c, 5d and 5e. | §1 states that 5c-5e are not independent checks on Watcher B. Only the span check (raw_text[start:end] == quote against the raw bytes) and the recount fail differently from B. |
| R5 | Accepted | 10 requests x 10 s + 30 s Retry-After = 130 s, which is more than 120 s. | max_wall_clock_seconds = 180 in §5 and config/run.json. |
| R6 | Accepted | §4 allows one retry per request and O32 drops one control per retry; with 9 URL GETs, a fourth retried request has no control left to drop (C3). | URL GETs are never retried: a 429 or timeout on a URL gives url_status not_checked with its reason code. The one 429 retry (O25) applies only to the listing request, and the recorded change is "waited N s per Retry-After" in the trace. Resolves C3 and narrows C5. |
| R7 | Accepted | grep -n marker PLAN.md: the phrase appears in E12 and the liveness rule with no definition anywhere. | closed = final status 404 or 410, or a final URL path that differs from the requested posting path after redirects, or a match in a versioned marker phrase list. Record the redirect chain and the final URL. |
| R8 | Accepted | §1 step 4 allows only keep or reject, while O12 and O13 can return Not checked. The absence constraint has no span to quote. | Watcher B decides keep / reject / cannot_tell; any Not checked constraint gives cannot_tell. For the absence constraint the evidence is the field scanned, its length, the phrase-list version, and 0 matches. |
| R9 | Accepted | O32 fixes 6 gone and 3 controls with no rule if fewer exist. | Fewer than 6 gone: take all of them and report N. Fewer than 3 controls: take all of them. Never backfill. Actual N stated in SUMMARY.md. |
| R10 | Accepted | §4's check-failure row and the memory-exists row both say no reason code is named. | Add CHECK_FAILED, MEMORY_EXISTS, RUBRIC_MISMATCH, GATE_DISALLOWED; every §4 row names a code. |
| R11 | Accepted | §2's executability row for step 2 requires the O10 gate result, but step 2 only fetches boards-api.greenhouse.io. | Move the O10 gate condition from step 2 to step 5a only. |
| R12 | Modified | grep -n -i timestamp recon/recon_report.md: recon says the raw files record no Date header or request time, and the fetch time is known only from the JS2 ledger, the trace run id and the commit dates. | Rename captured_at to ledger_timestamp, and record request_time: unknown for v1, so v1's time evidence is not presented as the same kind as v2's Date header. |
| R13 | Rejected | The Nov 10 capture was a real fetch, but JS4 does not fetch day 1 again: it rebuilds memory from saved bytes. | Keep seeded_js2_raw. The two-day diff is described everywhere as "Nov 10 JS2 capture, seeded into JS4, vs Dec 6 live fetch". |
| R14 | Accepted | Ran git log -S"v3" on ../js3-filter-tool-score/README.md. Result: 6b9af0f 2026-11-25. | C1 records this as where the v3 label entered the README. No further reason is claimed. |

## Counterexample chosen

R1. I first picked R5 (the 130 s vs 120 s budget), but R1 is a case where the plan, correct on every edge, still gives the wrong answer. A posting still in both the Nov 10 and today's listings, outside the 3 URL controls, would show as live in v1 and not_verified_live in v2, so the fresh-is-not-true report would list still-open postings as gone. I checked it by reading E12 and the O32 numbers and counting: 392 - G postings are affected. The plan changed to store listing and URL results separately, with a disputed state.

Wording of this file was corrected with Claude (claude.ai, 2026-12-06) after it pointed out rows where my change did the opposite of the review item (R4, R11), answered a different question (R9, R14), or accepted an item without applying it (R1, R13). The decisions, including the R13 rejection, are mine.

## Follow-up decisions after applying the review (2026-12-06)

Claude Code applied the review (prompts/04_apply_review.md) and listed six gaps. My decisions:

1. config/run.json does not exist yet; it is created during the build with max_wall_clock_seconds = 180. No plan change.
2. The instruction-like-text row in §4 gets the reason code INJECTION_FLAGGED. It is informational; the run continues.
3. url_status is open (final status 200, final path equal to the requested posting path, no marker match), closed (404 or 410, a changed final path, or a marker match), or not_checked (no GET made, or any other status such as 403, 500, 429 or timeout, with its reason code). Derived status, first match wins: disputed (unlisted and open, or listed and closed), then gone (unlisted), then live (listed). not_verified_live is retired; those rows become url_status not_checked with their reason code. If the listing request itself fails, the run stops and no v2 is written.
4. Watcher B: reject if any constraint fails with span evidence; otherwise cannot_tell if any constraint is Not checked; otherwise keep. This reverses the order Claude Code chose.
5. R13 stays rejected (label kept), but step 8 and the summary describe the diff as "Nov 10 JS2 capture, seeded into JS4, vs Dec 6 live fetch".
6. The §6 conflict list stays as the pre-review record, with one line added saying which review item resolved each conflict.
