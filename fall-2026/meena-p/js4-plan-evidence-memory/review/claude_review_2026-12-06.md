# Review of PLAN.md (pre-review draft): Claude (claude.ai), 2026-12-06

Reviewer: Claude, first reviewer, in claude.ai. This is the full review text as given. Each criticism is a claim for Meena to verify, not a verdict. Items are ordered by severity.

## Must fix (the plan does the wrong thing as written)

### R1. Counterexample: "live" means two different things in v1 and v2, so the diff reports open postings as gone (C2, made concrete)

Take any posting P that is in the Nov 10 datadog listing, is still in today's listing, and is not one of the 3 controls in the O32 sample.
- **v1:** built from the day-1 listing only. No URL check was ever made on Nov 10, so P's v1 status can only come from listing presence. In effect, P is "live".
- **v2:** E12 allows `live` only where the id is in the day-2 listing **and** http_status == 200 **and** there is no closed marker (D4). P has no URL check, so E12 forces `not_verified_live`.
- **Result:** P moves from live to not_verified_live with no evidence that it closed. With 395 postings on day 1, at most 9 URL GETs, and only 3 controls, that's nearly every still-listed posting. The fresh-is-not-true report ("memory lists as live, but it's gone") would then be swamped by postings that are still open. That's a false positive the plan produces by construction.
- **How to verify without running anything:** read E12 in §3 together with the O32 numbers in §5, and count. There are 395 day-1 ids; minus the gone ones, minus 3 controls, every other still-listed posting changes status.
- **Suggested fix:** store the two checks separately and never collapse them:
  - `listing_status` is `listed` or `unlisted`, for every id, every version
  - `url_status` is `open`, `closed`, or `not_checked`, recorded only where a URL GET happened
  - derived: `live` = listed and url_status ≠ closed; `gone` = unlisted; `disputed` = (unlisted and url open) or (listed and url closed)

  v1 records `url_status: not_checked` for every id. The diff compares like with like (listing to listing), and fresh-is-not-true uses `unlisted`, with the URL results for the 6 sampled gone postings shown beside it. This also settles C2, and it turns the "listing says gone but the URL is still 200" case into a named state (`disputed`) instead of an accident.

### R2. Step 1 reads `../js2-loop-tools-diff` at run time, so the Canvas zip can't run step 1, and E4 fails on a fresh clone of the zip

O4 says copy the bytes so the folder is self-contained. But step 1 does the copying, and §1's Read column still lists `../js2-…`. Make the copy a one-time setup, committed in `data/day1/` with the ledger values in a small `data/day1/SOURCE.json`. Then step 1 reads only `data/day1/`, and E1/E4 compare against `SOURCE.json`, not the JS2 ledger.

### R3. Two workers never actually contend for the shared notes

Step 7 is a single step after step 6, and A and B never write concurrently or interleaved. That leaves nothing for the stale-write path (O23) or the premortem to exercise in a real run. Split step 7 into 7A and 7B. Each reads notes version N, and both write. The second write must be rejected and then go through O23's re-read-and-retry. Record both attempts in the trace.

### R4. Watcher B is built from the same rules as checks 5c–5e, so those checks can't verify B

O8's three constraints (US location, no sponsorship phrase, a pay range) are the same rules as 5c, 5d, and 5e (O11–O13). If the evidence matrix lists 5c–5e as checks on B's claims, that's the same code checking itself. Keep B as a second scoring scheme, but state plainly in §1 that 5c–5e are not independent of B. The only checks that fail differently from B are the span check (raw_text[start:end] == quote, against the raw bytes) and the recount.

### R5. The wall-clock budget can't hold the worst case (G3)

10 requests × a 10 s timeout = 100 s, plus a 30 s Retry-After wait = 130 s, which is more than 120 s. Either raise `max_wall_clock_seconds` to 180, or cut the per-request timeout. Otherwise a budget stop can fire inside a run that obeyed every other rule.

### R6. Retries on URL GETs make C3 and C5 unsolvable; remove them

Allow the one 429 retry (O25) only for the listing request. URL GETs are never retried: a 429 or timeout gives `url_status: not_checked`, with the reason code. That removes C3 (there's no control to drop) and narrows C5 to one request, where the recorded change is "waited N s per Retry-After", logged in the trace.

### R7. "No closed/expired marker" and redirects are untestable as written

E12 depends on a closed marker that isn't defined anywhere. A closed posting on a company careers site often redirects to a search or listing page that returns 200. Record the full redirect chain and the final URL. Define `closed` as: final status 404 or 410, **or** a final URL path that differs from the requested posting path, **or** a fixed marker phrase list (versioned, like O12). Without that, `url_status` is a judgment, not a condition.

## Should fix (gaps a stranger would trip on)

### R8. Watcher B has no third outcome (C4)

When a constraint is "Not checked" (paraphrased sponsorship text, hourly or non-USD pay), B must not silently reject or keep. Make B's decision `keep`, `reject`, or `cannot_tell`, with "Not checked" leading to `cannot_tell`. For the absence constraint ("no 'no sponsorship' phrase"), there is no span. Record instead the field scanned, its length, the phrase-list version, and "0 matches". That is still a mechanical condition.

### R9. Sample shortfall (G2)

If fewer than 6 postings are gone, take all of them and report the count. Don't backfill with controls. If there are fewer than 3 controls, take all of them. State the actual N in the summary.

### R10. Missing reason codes (G1)

Add `CHECK_FAILED`, `MEMORY_EXISTS`, `RUBRIC_MISMATCH`, and `GATE_DISALLOWED`, so every row in §4 names a code.

### R11. Step 2's precondition includes the O10 gate, which only concerns step 5a

As written, a robots or terms refusal for `careers.datadoghq.com` would also block the listing fetch from `boards-api.greenhouse.io`. Move the gate condition to step 5a only.

### R12. `captured_at == ledger timestamp` overstates what the ledger proves

The JS2 ledger timestamp is when JS2 wrote its ledger entry, not an HTTP request time, and no Date header exists (R§2). Name the field `ledger_timestamp` and add `request_time: unknown` for v1, so v1's time evidence isn't presented as the same kind of evidence as v2's.

## Your call (I'd push, but it's a judgment)

### R13. `seeded_js2_raw` (D6, E1)

Day 1 was a real fetch on Nov 10. In the assignment's wording, "seeded" means a second run against a saved response. Labeling a real earlier fetch "seeded" undersells a genuine three-week diff, and it labels the run wrongly in the other direction. A more accurate label is `fetched_js2_2026-11-10`, with the evidence note "ledger + commit; no Date header". If you keep "seeded", the two-day diff must be described as seeded everywhere.

### R14. C1: why the README says v3

D3 asks you to log *why* the mismatch existed. One command would likely answer it, using git log's -S option on the string "v3" against the JS3 README. If it shows the commit where "v3" entered the README, record that commit. If it's still unclear, write "reason unknown; README text introduced in commit X". Either one satisfies D3.

## Not a problem

- The acyclicity argument (u < v for every edge) is correct and re-checkable.
- E5's `date_header` key-present-null-allowed rule is exactly right.
- O17, O18, and O20 (stop on existing memory, stop or refuse on SHA mismatch) are the right strictness.

## Housekeeping

Three inline markers still read `OPEN: [C1]`, `OPEN: [C2]`, `OPEN: [C3]` (in the header, E14, and §4). They will trip the guard and the auditor. Rename them to point at §6 before committing.
