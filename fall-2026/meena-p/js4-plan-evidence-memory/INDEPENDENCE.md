# INDEPENDENCE.md: how independent are Watcher A and Watcher B?

Drafted by Claude Code, 2026-12-06 (prompts/08_watchers_premortem.md). Verified by Meena, 2026-12-06: the shared-location claim was confirmed with a column-aware count of runs/B_day1_filter_A.csv and runs/B_day1_rubric_B.csv (X3 in rules_fired for 178 of 395 rows; B1 in constraints_failed for 178 of 395). My own conclusion is at the end.

Short answer: they are two different rule sets run over the same bytes by the same code
base. They are not independent observers. Where they overlap (location), they agree by
construction, so that agreement is evidence of nothing beyond the code running consistently.

## What they share

| Shared | Where | Consequence |
|---|---|---|
| The same fetched bytes | Both read the same listing body (day 1: `data/day1/greenhouse_datadog_attempt1.body`, sha256 `1d3803ae…`). PLAN step 2B: "Watcher B applies a second scoring rubric to Watcher A's fetched postings" (O5, D2). | A truncated, stale or wrong listing misleads both in the same way. Neither can tell whether a posting is still open. |
| The same loader | `src/postings.py`: the same `html_to_text` description, the same location string (`unknown` when empty), the same handling of missing titles. | An extraction bug (lost text, merged words) is invisible to both. span_check also uses `html_to_text` for description spans, so it cannot catch it either. |
| The same location rule | A's exclusion X3 and B's constraint B1 both call `src/location.py` `classify`. | On day 1, X3 fired for 178 postings and B1 failed for the same 178; they agree on all 395 location verdicts. That agreement is guaranteed by the shared function. A missing US city in `US_CITIES` would be wrong in both. |
| Sponsorship and pay rules | Only B uses them (B2, B3 via `src/checks.py`). FILTER.md f526811d has no sponsorship or pay rule, so A does not overlap with B here. Checks 5c–5e are the same functions B uses (REVIEW R4). | The 5c–5e check rows cannot confirm B's decisions; they recompute them. |
| The same machine, interpreter and process code | Python 3.12.15 in `.venv`; the same `src/` modules; in the contention run the two watchers are separate OS processes started from the same code. | Separate processes test the store's locking, not the judgment. Anything environment-wide (a locale, a library version) affects both. |
| No model | Both are deterministic rule sets. No model is called, so there are no sampling differences, and no "second opinion" in the sense of a different reader. | Re-running either watcher on the same bytes gives the same answer; repeating a run adds no evidence. |

## What differs

| | Watcher A | Watcher B |
|---|---|---|
| Rule source | FILTER.md at f526811d (`src/FILTER.md`, A3), implemented by `src/filter_v3.py` (A1) | `rubric_B.md` v1, implemented by `src/watcher_b.py` |
| What it asks | Is this an entry-level data/ML/BI role for the persona? Role rules R1–R5 on the title, topic rules T1–T5 on the description, exclusions X1–X5 (seniority, internships, non-data functions, non-US location, experience or PhD requirements), threshold 5 | Does the posting meet three explicit constraints? B1 US or remote-US location, B2 no "no sponsorship" phrase (O12), B3 a USD non-hourly pay range (O13) |
| Decision values | KEPT / REJECTED / CANNOT_TELL | keep / reject / cannot_tell, with precedence reject, then cannot_tell, then keep (follow-up 4) |
| Evidence | rule ids fired and a score | quoted spans, or absence records, per constraint |

## Is their agreement evidence of anything?

Day 1 (395 postings): A REJECTED all 395 (no posting matched a core role rule R1–R4, and
most also hit X1, X3, X4 or X5). B kept 212, rejected 179, and said cannot_tell for 4.

| A \ B | keep | reject | cannot_tell |
|---|---|---|---|
| REJECTED | 212 | 179 | 4 |

- **Where they agree** (A REJECTED and B reject, 179 postings): 178 of these fail on location,
  which is the same `location.py` call in both. That agreement is not corroboration; it is one
  rule counted twice. The remaining 1 is rejected by B for a missing pay range, which A does
  not look at, so A and B agree there for unrelated reasons.
- **Where they disagree** (A REJECTED and B keep, 212 postings): this is expected, because they
  answer different questions. B's keep means "US, no refusal phrase, USD pay range", not
  "relevant to the persona". The disagreement shows that the rule sets differ; it does not
  show that either is wrong.
- **What agreement could mean, at most**: if both keep a posting, it has passed two different
  rule sets over the same text. That narrows the shortlist; it is not two independent
  confirmations that the posting is real, open, or suitable. Agreement on location is no
  evidence at all, because it is the same function.
- **What would be independent**: per REVIEW R4 and EVIDENCE_MATRIX.md, only span_check (quotes
  against the raw bytes) and summary_recount (numbers against the written files) fail
  differently from the producers. For liveness, the day-2 URL check reads a different source
  (the posting page) than the listing, so listing and URL agreement is the closest thing to two
  sources in this design; it has not run yet.

Not overstated: nothing in this design gives an independent judgment of whether a posting is
a good match. That is Meena's call.

Verified by Meena Periasamy, 2026-12-06: sharing fetched bytes, `postings.py`, and `location.py` means Watcher A and Watcher B do not give independent verification of the same inputs or location logic.

## My conclusion (Meena)

My conclusion: Watcher A and Watcher B are two rule sets over the same bytes, not two opinions. Their agreement on location is guaranteed by the shared location.py, so I do not count it as evidence. The only check in this agent that fails differently from both watchers is the URL GET against Datadog's own careers host, plus the recounts that read the written files instead of the watchers' counters.
