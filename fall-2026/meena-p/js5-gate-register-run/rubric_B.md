# rubric_B.md: Watcher B's explicit-constraint rubric

Version: v1

Source: DECISIONS.md D2 and O8; REVIEW.md R8 and follow-up decision 4; PLAN.md §1 step 4.
Implemented by `src/watcher_b.py`. Drafted by Claude Code 2026-12-06 from those decisions;
the wording of the decisions is Meena's. Constraint rules reuse the checks in `src/checks.py`,
so checks 5c–5e are not independent of Watcher B (REVIEW R4).

Watcher B reads every posting in the listing (D2) and decides `keep`, `reject` or
`cannot_tell`.

## Constraints

| # | Constraint (O8) | Passes | Fails (evidence) | Not checked |
|---|---|---|---|---|
| B1 | US or remote-US location | `src/location.py` (O11) says US | location.py says NON_US (span: the location field, or the description's "Available Location(s)" line) | location.py says AMBIGUOUS (the location names no place) |
| B2 | No "no sponsorship" phrase | no O12 `no_sponsorship` phrase: either `sponsorship_available` (span) or `not_stated` (absence evidence: field scanned, its length, phrase-list version `o12_v1`, 0 matches) | an O12 `no_sponsorship` phrase matched (span) | sponsorship wording that none of the O12 phrases match (span of the wording) |
| B3 | A pay range present | O13 `pay_stated`: a USD, non-hourly range (span; min, max, currency, period) | no range with a currency symbol or code (absence evidence: field scanned, its length, `o13_v1`, 0 matches) | hourly, non-USD, or `$` with no currency code (span) |

## Decision (follow-up decision 4, in this order)

1. `reject` if any constraint fails with its evidence.
2. otherwise `cannot_tell` if any constraint is Not checked.
3. otherwise `keep`.

Open interpretation, for Meena: follow-up 4 says "fails with span evidence". B3 fails on the
absence of a pay range, which has absence evidence, not a span. v1 treats that absence
evidence as the failure's evidence, so a posting with no pay range is rejected.
