# SOURCES

Who and what produced each part of JS5. Written by Claude Code (prompts/05_docs.md) from the
prompts in `prompts/`, `src/COPIED_FROM.md` and the git log; the section "Written or decided by
Meena" lists file names only.

## Started from

- JS4 (Job-Search Agent 4) at commit `7364691`: every file copied into `src/`, `config/`,
  `rubric_B.md` and `data/js4_day2/` (SEEDED) is listed with its sha256 in
  [src/COPIED_FROM.md](src/COPIED_FROM.md) and [data/js4_day2/SOURCE.json](data/js4_day2/SOURCE.json).
- Through JS4: JS2 commit `5312b33` (fetch and policy code) and JS3 commit `ef587a5` (filter,
  location, postings code and FILTER.md), as recorded in
  [JS4 src/COPIED_FROM.md](https://github.com/meenuviji/info-7375-prompt-engineering-for-generative-ai/blob/7364691587b14542cf7bedd3d74a846e4dbda1c8/fall-2026/meena-p/js4-plan-evidence-memory/src/COPIED_FROM.md).
- The folder skeleton (`.gitignore`, `requirements.txt`, `audit_submission.py`,
  `tests/test_audit_submission.py`) was copied from JS4 `7364691` in commit `6073b70`; no prompt file
  for that step is in `prompts/`.

## External sources

- Greenhouse public job-board API, board `datadog`:
  `https://boards-api.greenhouse.io/v1/boards/datadog/jobs?content=true` (GET, no login). Fetched by
  JS4 on 2026-12-07 00:42 UTC (SEEDED copy in `data/js4_day2/`) and by JS5 on 2026-12-14 00:57 UTC
  ([runs/L_20261214T005759Z/LIVE_RUN.txt](runs/L_20261214T005759Z/LIVE_RUN.txt)).
- Datadog posting pages, `https://careers.datadoghq.com/detail/<id>/?gh_jid=<id>` (GET, no login):
  4 pages fetched on 2026-12-14 UTC ([runs/F_controlled_failure.txt](runs/F_controlled_failure.txt)).

## Produced by Claude Code

| Prompt | Files |
|---|---|
| [prompts/01_auditor.md](prompts/01_auditor.md) | `audit_submission.py` and `tests/test_audit_submission.py` adapted for JS5 |
| [prompts/02_gate.md](prompts/02_gate.md) | `src/proposal.py`, `src/fingerprint.py`, `src/gate.py`, `src/evaldata.py`, `src/COPIED_FROM.md`, the copies in `src/`, `config/`, `rubric_B.md`, `data/js4_day2/` (SEEDED), `eval/eval_set.json`, `eval/CONSTRUCTED_*.json`, `scripts/approve.py`, `scripts/build_eval_set.py`, `scripts/run_eval.py`, `scripts/stale_proposal_gate.py`, `tests/test_gate.py`; records `runs/A_tests.txt`, `runs/E_eval.txt`, `runs/A_stale_proposal_gate.txt`, `runs/eval/`, `runs/proposals/20261207T004201Z/` |
| follow-up to prompts/02_gate.md (instruction given in the session, not saved as a prompt file) | `batch_index` and `batch_count` added to the fingerprint in `src/fingerprint.py`; the batch-relabel test in `tests/test_gate.py` |
| [prompts/03_fixes.md](prompts/03_fixes.md) | `src/gate.py` (EMPTY_PROPOSAL), `src/proposal.py` (atomic writes), `scripts/stale_proposal_gate.py` (`--batch-dir`), `scripts/controlled_failure.py`, `scripts/escalation_constructed.py`, `scripts/eval_split.py`, `scripts/auth_wording_real.py`, `config/run.json` (budget 15) and its entry in `src/COPIED_FROM.md`, `tests/test_gate.py`, `tests/test_controlled_failure.py`, `notes/03_fixes_facts.md` (facts only); records `runs/A_stale_proposal_gate_03fixes.txt`, `runs/E_eval_split.txt`, `runs/E_auth_wording_real.txt`, `runs/H_escalation_CONSTRUCTED.txt`, `runs/H_escalation_CONSTRUCTED/`, `runs/C_tests_fixes.txt`, `runs/C_audit_fixes.txt` |
| [prompts/04_live_tools.md](prompts/04_live_tools.md) | `scripts/live_run.py`, `scripts/fingerprint_change.py`, `tests/test_live_tools.py`; records `runs/C_tests_live_tools.txt`, `runs/C_audit_live_tools.txt` |
| [prompts/05_docs.md](prompts/05_docs.md) | `README.md`, `SOURCES.md`, `CLAIMS.md`, `claims/claims.json`, `scripts/check_claims.py`, `tests/test_check_claims.py`, `packet/01_brief.md` to `packet/10_transfer_reflection.md`; records `runs/C_claims_check.txt`, `runs/C_packet_links.txt`, `runs/C_tests_docs.txt`, `runs/C_audit_docs.txt` |
| [prompts/06_claims_fixes.md](prompts/06_claims_fixes.md) | `prompts/06_claims_fixes.md` (new), `claims/claims.json` (C12 and C13 reworded), `scripts/check_claims.py` (output path `runs/C_claims_check_06.txt`, header text, CLAIMS.md replaced on regeneration), `CLAIMS.md` (regenerated), `README.md` (test-count line), `packet/07_evidence.md` (status source), `SOURCES.md` (this row); records `runs/C_claims_check_06.txt`, `runs/C_tests_06.txt`, `runs/C_audit_06.txt` |

Records written by Claude Code's scripts when Meena ran them (2026-12-14 UTC):
`runs/L_20261214T005759Z/` and `runs/live_latest.json` (`scripts/live_run.py`),
`runs/F_controlled_failure.txt` and `runs/F_controlled_failure/` (`scripts/controlled_failure.py --live`),
`runs/G_fingerprint_change_CONSTRUCTED/` and `runs/G_fingerprint_change_CONSTRUCTED.txt`
(`scripts/fingerprint_change.py`), `runs/approvals.jsonl` (`scripts/approve.py`).

## Contributed by Claude (claude.ai)

- The step plans and runbooks for JS5.
- The Claude Code prompts in [prompts/03_fixes.md](prompts/03_fixes.md),
  [prompts/04_live_tools.md](prompts/04_live_tools.md) and [prompts/05_docs.md](prompts/05_docs.md).
- Review of terminal output between steps.
- Skeletons, facts only, for the APPROVAL.md amendments and the CONTROLLED_FAILURE.md note.
- The review in `review/`, review/claude_review_2026-12-13.md (2026-12-13, saved verbatim).
- Review of the FRICTIONAL.md draft before commit 1c4f353, with suggested attribution rewording.
- The wording change "unchanged in substance" to "unchanged" in the APPROVAL.md amendments preamble.
- The Claude Code prompt in prompts/06_claims_fixes.md.
- Skeletons, with facts from the records and blanks for Meena, for AUDIT_NOTE.md sections 2-4 and SIGNOFF.md.

## Written or decided by Meena

- `APPROVAL.md`: sections 1-6, and the "Why I accept this" text of AM1-AM4
- `CONTROLLED_FAILURE.md`: the prediction, and her sentences in the pre-run note and in Result
- `notes/eye_check_2026-12-13.md`
- `notes/terms_check_2026-12-13.md`
- the approval in `runs/approvals.jsonl`
- `REGISTER.md`
- `DECISION.md`
- `AUDIT_NOTE.md`: judgments and Gap Account
- `SIGNOFF.md`
- `FRICTIONAL.md`

Other AI tools used for wording: none
