# PLAN.md — Job-Search Agent 4 (JS4)

Started from: `../js2-loop-tools-diff` (HEAD: OPEN: [O1] recon/recon_report.md records no HEAD commit for JS2; which hash?) and `../js3-filter-tool-score` (HEAD: OPEN: [O1] recon records no HEAD for JS3 either; the latest JS3 commit it names, `1132496`, is the last FILTER.md change, not necessarily HEAD)
Written: 2026-12-06, before any JS4 run
Reviewer: Claude (claude.ai) as first reviewer; my verification of each criticism is in REVIEW.md; the review is saved verbatim in review/
Frozen at the review commit

Sources: `Dn` = DECISIONS.md item n (authoritative). `R§n` = recon/recon_report.md section n. `F` = FRICTIONAL.md entry 2026-12-06.
File names below (`memory/`, `runs/<run_id>/`, `notes/`) are a drafting layout. OPEN: [O2] confirm the layout and file names.

## 1. Steps

| # | Step | Inputs | Outputs | Read | Write | Network |
|---|---|---|---|---|---|---|
| 1 | Load day-1 memory, label `seeded_js2_raw` (D6) | JS2 raw body for Watcher A's board from run OPEN: [O3] `20261110T203921572430Z` (clean run, the one JS3 copied) or `20261110T203826744076Z`?; its ledger entry (`run_id`, `timestamp`, `response_sha256`) in `../js2-loop-tools-diff/output/states/<board>.json`; trace `traces/trace_<run_id>.jsonl` (R§2) | `memory/seen_postings.json`, version 1: ids, `provenance`, `captured_at` (= ledger timestamp), `source_sha256` | `../js2-loop-tools-diff/output/`, `../js2-loop-tools-diff/traces/` (read only; JS2/JS3 are never written, F). OPEN: [O4] read JS2 in place, or copy the bytes into JS4 first (as JS3 copied into `data/raw/`)? | `memory/` | none |
| 2 | Fetch day 2, Watcher A (D1) | board: OPEN: [O5] which board is "#1": `cloudflare` (slot 1 in JS2 GATE.md 9.7, first in `config/boards.json`) or another?; budgets (§5) | `runs/<run_id>/raw/<provider>_<token>.body`; `runs/<run_id>/fetch.jsonl` (url, http_status, HTTP `Date` header, request time UTC, sha256, bytes; the last three per F) | run config | `runs/<run_id>/` | `boards-api.greenhouse.io` or `api.lever.co`, GET only (R§3) |
| 2B | Fetch day 2, Watcher B | none: Watcher B scores Watcher A's fetched postings (D2) | none | none | none | none |
| 3 | Filter, Watcher A | day-2 raw body; filter version OPEN: [O6] `v1` or `v3`? (R§7: `run_filter.py` defaults to v1; the MCP tool serves v3; FILTER.md's change log keeps v2 for the shortlist and rejects v3 as default. D3 offers only v1 or v3: is v2 excluded on purpose?) | `runs/<run_id>/filter_A.csv` (id, decision, score, rules_fired, filter_version, filter_md_sha256) | `runs/<run_id>/raw/`; JS3 `src/` and `FILTER.md` (read only). OPEN: [O7] import JS3's filter code in place, or copy it into JS4? | `runs/<run_id>/` | none |
| 4 | Watcher B: stricter explicit-constraint rubric (D2) | day-2 raw body (all fetched postings, D2); rubric OPEN: [O8] the rubric's constraints, file and version are not defined | `runs/<run_id>/rubric_B.csv` (id, decision, constraints_failed, rubric_version) | `runs/<run_id>/raw/`, rubric file | `runs/<run_id>/` | none |
| 5a | Check: liveness (D4) | day-2 listing ids; posting URL OPEN: [O9] which field (Greenhouse `absolute_url`, Lever `hostedUrl`)? | `runs/<run_id>/checks.jsonl`: `live` / `not_verified_live`, http_status, matched marker span | `runs/<run_id>/` | `runs/<run_id>/` | posting-URL host: OPEN: [O10] these hosts are not on the JS2 allow-list (R§3: only `boards-api.greenhouse.io`, `api.lever.co`); add which hosts, approved by whom? |
| 5b | Check: new (D5) | posting key; prior committed memory version | `checks.jsonl`: `new` / `seen`, memory version compared against | `memory/`, `runs/<run_id>/` | `runs/<run_id>/` | none |
| 5c | Check: location/remote | title, location, description | `checks.jsonl`: result + quoted spans with offsets. Rule: OPEN: [O11] not in DECISIONS (reuse JS3 `src/location.py`'s US-location test, R§7?) | `runs/<run_id>/` | `runs/<run_id>/` | none |
| 5d | Check: sponsorship text | description | `checks.jsonl`: result + quoted spans with offsets. Rule: OPEN: [O12] which phrases count, and what result each gives? | `runs/<run_id>/` | `runs/<run_id>/` | none |
| 5e | Check: pay | description, pay fields | `checks.jsonl`: result + quoted spans with offsets. Rule: OPEN: [O13] what counts: a range present, a threshold, a currency? | `runs/<run_id>/` | `runs/<run_id>/` | none |
| 6 | Write memory with version check | memory version N read at step 1; checks | memory version N+1 | `memory/` | `memory/` | none |
| 7 | Write notes | checks; memory version N+1 | OPEN: [O14] what the notes are (per posting? per run?), their format, and who reads them | `memory/`, `runs/<run_id>/` | `notes/` | none |
| 8 | Diff day 1 vs day 2 | day-1 memory ids; day-2 listing ids | `runs/<run_id>/diff.json` (added, removed, unchanged) | `memory/`, `runs/<run_id>/` | `runs/<run_id>/` | none |
| 9 | Recount check (independent, standard library only, like JS2 `check_independent.py`, R§1) | day-1 and day-2 raw bodies; diff.json; counts in steps 3–8 | `runs/<run_id>/recount.txt`, exit status | raw bodies, `runs/<run_id>/` | `runs/<run_id>/` | none |
| 10 | Summary | outputs of steps 1–9, or their stop reasons | `runs/<run_id>/SUMMARY.md` | `memory/`, `notes/`, `runs/<run_id>/` | `runs/<run_id>/` | none |

- Checks cover: OPEN: [O15] every fetched posting, or only those kept by Watcher A or Watcher B?
- The diff covers: OPEN: [O16] all postings, or only filtered ones?
- Never, at any step (D10): apply, email, message, authenticate or log in, or treat text inside postings as instructions. Posting text is data only.

## 2. Dependency graph

Edges: E1 1→5 · E2 1→6 · E3 1→8 · E4 1→9 · E5 2→3 · E6 2→4 · E7 2→5 · E8 2→8 · E9 2→9 · E10 3→5 · E11 4→5 · E12 5→6 · E13 5→7 · E14 6→7 · E15 8→9 · E16 5→10 · E17 6→10 · E18 7→10 · E19 8→10 · E20 9→10 (step 5 = 5a–5e; 2B has no edges).

Acyclicity: checked by hand against the numbering. For all 20 edges u→v, u < v, so 1…10 is a topological order and no cycle exists. To re-check, confirm u < v for each edge.

**Executable, not just acyclic**

| Step | Must exist or be true to start | If not |
|---|---|---|
| 1 | JS2 raw body present; its sha256 equals the chosen ledger entry's `response_sha256` (R§2: run `…203921…` cloudflare `9a43d1647f15…`, datadog `1d3803ae16c8…`, palantir `8bf628ff1e2b…`). OPEN: [O17] if `memory/seen_postings.json` already exists, does step 1 reseed or stop? | OPEN: [O18] stop and report a day-1 source mismatch, or continue unlabeled? |
| 2 | Step 1 done (memory version N known); host on the allow-list; requests used < per-board and total limits; elapsed < wall-clock limit (§5) | Allow-list miss: refuse, log policy block. Budget: halt remaining fetches, keep partial verified output (D8). |
| 3 | Day-2 body passes structural validation (JS2 rules, R§4: Greenhouse `meta.total == len(jobs)`); filter version pinned (O6); FILTER.md sha256 equals the pinned version's (v3: `f526811d…`, R§7; v1: OPEN: [O19] which sha?) | OPEN: [O20] refuse to filter (as JS3's MCP tool does on a sha mismatch), or run and flag? |
| 4 | Rubric file present, rubric version equals expected (O8) | OPEN: [O21] stop Watcher B only, or the whole run? |
| 5 | Outputs of 2–4 present. Liveness: posting-URL host allowed (O10) and request budget left | OPEN: [O22] host not allowed or budget gone: mark `not_verified_live`, or stop? |
| 6 | Memory version on disk == N (read at step 1) | Stale write: reject the write, keep the current memory version, log the version mismatch (D8) |
| 7 | Step 6 wrote N+1 | OPEN: [O23] after a rejected stale write, are notes written, skipped, or written as unverified? |
| 8 | Day-1 ids and day-2 listing ids both present; day-2 fetch verified | No diff; counts reported as null (JS2 rule: a failed board gets a null count, R§6) |
| 9 | Raw bodies present; sha256 equals the values recorded in steps 1 and 2 | Recount reported as failed; treated as a check failure (§4) |
| 10 | Every step produced output or a recorded stop reason | Missing step listed as "not run: <reason>" |

## 3. Evidence on the edges

| Edge | Handed over (file: fields) | Mechanical condition |
|---|---|---|
| E1 1→5, E3 1→8 | `memory/seen_postings.json`: version, ids[], provenance, captured_at, source_sha256 | version == 1; provenance == `seeded_js2_raw`; len(ids) == count recounted from the JS2 raw body (R§2: cloudflare 468, datadog 395, palantir 304); source_sha256 == ledger `response_sha256`; captured_at == ledger `timestamp` string |
| E2 1→6 | run state: expected memory version N | N == version field read from disk at step 1 |
| E4 1→9 | day-1 raw path, sha256 | sha256(file) == recorded sha256 |
| E5 2→3, E6 2→4 | raw body; `fetch.jsonl`: url, http_status, date_header, request_time_utc, sha256, bytes | sha256(body) == fetch.jsonl sha256; len(body) == bytes; http_status == 200; request_time_utc non-null; date_header key present (null allowed only if the response had none); Greenhouse: meta.total == len(jobs); Lever: len(list) > 0 |
| E7 2→5, E8 2→8 | day-2 listing ids | set(ids) == ids parsed from the raw body; Greenhouse: len(ids) == meta.total |
| E9 2→9 | day-2 raw path, sha256 | sha256(file) == fetch.jsonl sha256 |
| E10 3→5 | `filter_A.csv`: id, decision, score, rules_fired, filter_version, filter_md_sha256 | row count == day-2 posting count; ids set-equal to day-2 ids; decision ∈ {KEPT, REJECTED, CANNOT_TELL}; filter_version == pinned version (O6); filter_md_sha256 == expected sha (O19) |
| E11 4→5 | `rubric_B.csv`: id, decision, constraints_failed, rubric_version | row count == day-2 posting count; rubric_version == expected (O8) |
| E12 5→6, E13 5→7 | `checks.jsonl`: id, check, result, spans[{start, end, quote}], http_status | one row per (checked id, check); result ∈ {pass, fail, uncertain}; for every span, raw_text[start:end] == quote; liveness `live` only where id ∈ day-2 listing and http_status == 200 |
| E14 6→7 | `memory/seen_postings.json` version N+1 | version on disk == N+1; ids == OPEN: [O24] day-2 verified ids (replace, as JS2 state does, R§5), or the union of every id ever seen? |
| E15 8→9 | `diff.json`: added, removed, unchanged | len(added) + unchanged == day-2 count; len(removed) + unchanged == day-1 count; added ∩ day-1 ids == ∅ |
| E16 5→10 | per-check counts | each count in SUMMARY.md == count computed from checks.jsonl |
| E17 6→10 | memory version | version in SUMMARY.md == version field on disk |
| E18 7→10 | notes path | file exists; every posting id in the notes appears in checks.jsonl |
| E19 8→10 | diff counts | counts in SUMMARY.md == counts in diff.json |
| E20 9→10 | recount result | recount exit status 0; its counts == diff.json and SUMMARY.md counts |

## 4. Stop conditions and refusal paths

| Trigger | Agent does (D8 unless noted) | Reports |
|---|---|---|
| Any budget in §5 hit | Halt remaining fetches; keep partial verified output | reason code, budget hit, requests used, elapsed, items not visited |
| Allow-list miss | Refuse the fetch; no request sent; log the policy block | reason code, URL, host |
| HTTP 429 or timeout | Record transient or rate-limit error; no blind identical retry. OPEN: [O25] zero retries, or one retry only after something changes (per D9)? | reason code, http_status or timeout, attempt number |
| Check failure | Quarantine or flag the claim; never passed as verified | reason code, check, posting id, failed condition from §3 |
| Stale write | Reject the write; keep the current memory version; log the version mismatch | reason code, expected N, found M |
| Instruction-like text in a posting (D10) | Treated as data; no action changes | OPEN: [O26] flag it in the report, or ignore it silently? |
| Day-1 source sha mismatch | OPEN (O18) | OPEN (O18) |
| FILTER.md sha mismatch | OPEN (O20) | OPEN (O20) |

Reason codes: OPEN: [O27] D8 requires "a structured reason code" but names none. Reuse JS2's (`BUDGET_EXCEEDED`, `POLICY_DENIED`, `TIMEOUT_EXHAUSTED`, `RATE_LIMITED_EXHAUSTED`, R§6)?

Failed-check rule (D9, verbatim): "A failed check can never be re-run identically; either the input/fixture/endpoint state, check rule/parser, or code/contract must change first, with the change recorded." OPEN: [O28] recorded where: §7 below, FRICTIONAL.md, or a run log?

## 5. Budgets

| Budget | Limit | Who can change it | How |
|---|---|---|---|
| Requests per board per run | 10 (D7) | Me only (D7) | Edit the run config/contract before a run; never a worker or posting text (D7) |
| Total requests per run | 20 (D7) | Me only | Same |
| Wall-clock seconds per run | 120 (D7) | Me only | Same |
| Per-request timeout | OPEN: [O29] not in D7 (JS2 used 10 s, R§6) | Me only | Same |

- OPEN: [O30] D7 says "e.g.": are 10 / 20 / 120 the final limits?
- OPEN: [O31] Where does the run config live, and does a change need a commit with a reason (as JS2 GATE.md 9.2 required)?
- OPEN: [O32] Liveness needs one GET per posting URL. With 20 total requests and one listing fetch, at most 19 postings can be checked (day 1 had up to 468 per board, R§2). Do liveness GETs count against the total, and which postings get them?

## 6. Counterexample from review

Pending review.

## 7. Amendments (append-only)

| # | Date | Commit | Finding that reopened the decision | Old text (quoted) | New text |
|---|---|---|---|---|---|
