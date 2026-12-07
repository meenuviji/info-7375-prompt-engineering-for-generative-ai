# SOURCES.md: where each part of this folder came from

Drafted by Claude Code, 2026-12-06 (prompts/10_writeup.md), from the prompt files, the
file headers and FRICTIONAL.md. Attribution follows what each file says about itself.

## Started from

| What | Source | Commit |
|---|---|---|
| `src/fetch.py`, `src/policy.py` (both changed, see `src/COPIED_FROM.md`) | `../js2-loop-tools-diff` | `5312b33` |
| Day-1 raw body `data/day1/greenhouse_datadog_attempt1.body` (JS2 run 20261110T203921572430Z) and its ledger entry, recorded in `data/day1/SOURCE.json` | `../js2-loop-tools-diff` | `5312b33` |
| `src/filter.py`, `src/config.py`, `src/location.py`, `src/postings.py`, `src/filter_v3.py`, `src/FILTER.md` (byte-identical) | `../js3-filter-tool-score` | `ef587a5` |
| Pins in `requirements.txt` | the JS2 and JS3 `requirements.txt` | as above |

Per-file sha256 values and every change are in `src/COPIED_FROM.md`. No git command was run
when copying, so the working trees were taken to equal those commits (per the recon).

Before the numbered prompts, Claude Code wrote `recon/recon_report.md` (facts about the
JS2 and JS3 code), saved to file as FRICTIONAL.md's first entry describes.

## Produced by Claude Code, by prompt

| Prompt | Produced |
|---|---|
| `prompts/01_audit_submission.md` | `audit_submission.py`, `tests/test_audit_submission.py`, `requirements.txt` (pytest), `.venv` |
| `prompts/02_draft_plan.md` | first draft of `PLAN.md` from DECISIONS.md and the recon, with OPEN items left for Meena |
| `prompts/03_resolve_open.md` | `PLAN.md` with Meena's answers folded in; surfaced conflicts C1-C6 and gaps G1-G3 |
| `prompts/04_apply_review.md` | `PLAN.md` sections 1-5 revised per REVIEW.md; listed six gaps |
| `prompts/05_apply_followups.md` | `PLAN.md` revised per REVIEW.md follow-up decisions 2-6 |
| `prompts/06_memory.md` | `data/day1/` and `SOURCE.json`; the copies in `src/` and `src/COPIED_FROM.md`; `src/runconfig.py`, `src/store.py`, `src/memory.py`, `src/day1.py`; `config/run.json`; `scripts/setup_day1.py`, `scripts/load_day1.py`; memory v1; `tests/test_store.py`, `tests/test_day1.py`; the A_ files and `day1_load/` in runs/ |
| `prompts/07_checks.md` | `src/fetch_url.py`, `src/checks.py`, `src/watcher_a.py`, `src/watcher_b.py`, `rubric_B.md` v1, `config/markers_v1.json` (drafted without seeing any careers page), `src/filter_v3.py` copy (A1); `scripts/run_day1_checks.py`, `scripts/summary_recount.py`; `tests/test_checks.py`; the B_ files in runs/ and `runs/PLANTED_summary.md`; the draft `EVIDENCE_MATRIX.md` |
| `prompts/08_watchers_premortem.md` | `src/FILTER.md` copy (A3); `requests` pins; `src/notes.py`, `src/contention.py`; `scripts/run_notes_contention.py`, `scripts/injection_test.py`, `scripts/trigger_premortem.py`; `tests/fixtures/CONSTRUCTED_injection_posting.json` and the injection pattern list `injection_v1`; `tests/test_notes_premortem.py`; the C_ files and workspaces in runs/; the draft `INDEPENDENCE.md` |
| `prompts/09_day2_run.md` | `scripts/run_day2.py`, `scripts/recount_day2.py`, `tests/test_run_day2.py`; the live run 20261207T004201Z (`runs/20261207T004201Z/`), memory v2, notes v3 and v4, `runs/D_run.txt`, `runs/D_diff_day1_day2.md`, `runs/D_fresh_not_true.md`, `runs/D_summary_recount.txt`, `runs/D_tests.txt` |
| `prompts/10_writeup.md` | the Run? cells of `EVIDENCE_MATRIX.md`, `README.md`, this file |

Claude Code also stopped before the live run when amendment A4 was committed twice with its
placeholders unfilled, and reported that PLAN.md had been truncated to 2 lines; it did not
repair either file (both are Meena's).

## Contributed by Claude in claude.ai

- The runbook prompts that became `prompts/01` to `prompts/10` (Meena sent them to Claude Code).
- The plan review, saved as `review/claude_review_2026-12-06.md`.
- Drafted wording of FRICTIONAL.md entries and corrections to REVIEW.md rows, as each file
  states ("Wording drafted with Claude (claude.ai); the events and decisions are mine";
  REVIEW.md line 26).
- The script for recording amendment A5, which truncated PLAN.md to 2 lines (`open('w')`
  emptied the file before it was read); Meena restored PLAN.md from git and re-appended A5
  (FRICTIONAL.md, "Gate and build D").

## Decided or written by Meena

- `DECISIONS.md` (decisions and the answers to OPEN items).
- The decisions in `REVIEW.md` (accepted, modified, rejected; the counterexample; the
  follow-up decisions).
- `PREMORTEM.md`.
- The O10 gate check: robots.txt (`runs/D_gate_robots.txt`), the terms-page reading, and
  the decision "allowed" in PLAN.md amendment A5; also the PLAN.md section 7 amendments.
- The four day-2 decisions before the live run (count redirects against the budget and
  fetch gone ids first; NOT_IN_URL_SAMPLE; field changes from the raw files; notes size).
- `SIGNOFF.md`, and the final judgments in `EVIDENCE_MATRIX.md` and `INDEPENDENCE.md`
  (every "DRAFT: Meena to verify" cell is Claude Code's draft until Meena verifies it).
- `FRICTIONAL.md` (Meena's log; Claude Code never writes it).

## Personal data and credentials

No real resume, contact list or credentials are in this folder. The search criteria come
from the rules in `src/FILTER.md` and `rubric_B.md`, not from a real resume; the persona in
`src/FILTER.md` ("Jordan Lee") is fictional, as the recon noted. A scan on 2026-12-06 found no
resume or CV files, no .env or key files, and no API-key or private-key patterns. The
day-1 and day-2 listing bodies are public Datadog job postings as Greenhouse served them;
any contact text inside them is the employer's own public posting text. The network code
sends no credentials (`src/fetch.py` passes `_no_auth`, so `~/.netrc` is not read), and no
run logged in, applied, emailed or messaged anyone.

Personal details that are present: Meena's name in documents, and the local path of this
checkout (under the user's home folder) in `recon/recon_report.md`, the saved pytest outputs
(the A_ to D_ tests files in runs/) and the day-2 run trace.
