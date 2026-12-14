# JS5: gate, register, run (Job-Search Agent 5)

The agent reads one public job board (datadog, through the Greenhouse board API), filters the
postings with two watchers for a fictional job-seeker, checks each kept posting's page, and builds
a shortlist that counts only after a person approves its exact fingerprint. The gate
([src/gate.py](src/gate.py)) decides whether an approval counts: APPROVED, REFUSED, DEFERRED or
ESCALATED, each with a reason code. The approval contract is [APPROVAL.md](APPROVAL.md).

Persona: Jordan Lee, fictional (defined in JS3's FILTER.md, copied as [src/FILTER.md](src/FILTER.md)).
No real résumé, contact details or work-authorization details are used anywhere.

- Language: Python 3.12.
- Toolchain: the standard library; `requests` (live transport only, [src/fetch.py](src/fetch.py));
  `pytest` for tests. Exact pins in [requirements.txt](requirements.txt).
- Started from: JS4 at commit `7364691` (Job-Search Agent 4). Every copied file and its sha256 is in
  [src/COPIED_FROM.md](src/COPIED_FROM.md); `config/run.json` was later changed (budget 10 -> 15,
  recorded there).

## Commands from a fresh clone

```bash
cd fall-2026/meena-p/js5-gate-register-run
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q                        # offline; no request is sent
.venv/bin/python audit_submission.py --stage build   # repository checks (read-only git)
.venv/bin/python scripts/check_claims.py             # claims vs evidence; prints only
```

The live commands, as they were run on 2026-12-14 UTC (they send requests; each refuses to run
again in this folder because its record exists, and no recorded file is ever overwritten):

```bash
.venv/bin/python scripts/live_run.py                 # refuses: runs/live_latest.json exists
.venv/bin/python scripts/controlled_failure.py --live \
  --listing runs/L_20261214T005759Z/raw/greenhouse_datadog_attempt1.body \
  --listing-fetched-at 2026-12-14T00:57:59.264079+00:00 --run-id 20261214T005759Z
                                                     # refuses: runs/F_controlled_failure.txt exists
.venv/bin/python scripts/fingerprint_change.py --build    # CONSTRUCTED; refuses: its folder exists
.venv/bin/python scripts/approve.py --approver 'Meena Periasamy' \
  --batch-file runs/G_fingerprint_change_CONSTRUCTED/batch_1.json --fingerprint <fingerprint>
.venv/bin/python scripts/fingerprint_change.py --check    # refuses: its record exists
```

`scripts/approve.py` is the only writer of [runs/approvals.jsonl](runs/approvals.jsonl); the agent
never runs it.

## What ran

Each line names the record it produced.

- The gate's first offline test suite passed: [runs/A_tests.txt](runs/A_tests.txt).
- The evaluation over the SEEDED JS4 Dec 6 postings plus CONSTRUCTED postings skipped 402 of 406 and
  let 3 CONSTRUCTED cases through: [runs/E_eval.txt](runs/E_eval.txt), split by source in
  [runs/E_eval_split.txt](runs/E_eval_split.txt).
- A proposal from the SEEDED Dec 6 data was DEFERRED STALE_DATA:
  [runs/A_stale_proposal_gate.txt](runs/A_stale_proposal_gate.txt); after the fix pass the same
  (empty) proposal was REFUSED EMPTY_PROPOSAL:
  [runs/A_stale_proposal_gate_03fixes.txt](runs/A_stale_proposal_gate_03fixes.txt).
- Work-authorization wording in the real Dec 6 postings was counted outside the equal-opportunity
  sentence: 1 posting matched a narrow pattern, and it did not come out not_stated (its sponsorship check was Not checked):
  [runs/E_auth_wording_real.txt](runs/E_auth_wording_real.txt).
- A CONSTRUCTED posting that mentions a security clearance was ESCALATED:
  [runs/H_escalation_CONSTRUCTED.txt](runs/H_escalation_CONSTRUCTED.txt).
- Test suites after the fix pass and the live-run tools passed:
  [runs/C_tests_fixes.txt](runs/C_tests_fixes.txt), [runs/C_tests_live_tools.txt](runs/C_tests_live_tools.txt)
  (86 tests); this documentation pass: [runs/C_tests_docs.txt](runs/C_tests_docs.txt) (92 tests).
- The live run (run id 20261214T005759Z) fetched 405 postings with 1 request; Watcher A kept 0,
  nothing was proposed, and the gate said REFUSED EMPTY_PROPOSAL:
  [runs/L_20261214T005759Z/LIVE_RUN.txt](runs/L_20261214T005759Z/LIVE_RUN.txt).
- The controlled failure (a SEEDED trigger batch) was REFUSED URL_CLOSED by the URL check: 2 gone
  ids returned 404, 2 controls returned 200; the recovery batch got a new fingerprint:
  [runs/F_controlled_failure.txt](runs/F_controlled_failure.txt) and
  [runs/F_controlled_failure/](runs/F_controlled_failure/7452669.json) (one record per id).
- Meena's approval of a CONSTRUCTED batch was APPROVED, and a copy with one bound field changed was
  REFUSED FINGERPRINT_MISMATCH: [runs/G_fingerprint_change_CONSTRUCTED.txt](runs/G_fingerprint_change_CONSTRUCTED.txt),
  approval record in [runs/approvals.jsonl](runs/approvals.jsonl).
- Every claim in [CLAIMS.md](CLAIMS.md) was checked against its evidence:
  [runs/C_claims_check_06.txt](runs/C_claims_check_06.txt) (supersedes [runs/C_claims_check.txt](runs/C_claims_check.txt)); the packet's links:
  [runs/C_packet_links.txt](runs/C_packet_links.txt).

## Seeded, constructed, live

- **SEEDED**: copied from JS4, never fetched by JS5. [data/js4_day2/](data/js4_day2/SOURCE.json)
  holds the Dec 6 listing body (fetched 2026-12-07 00:42 UTC), JS4 memory v2 and JS4's 9 URL checks,
  with sources and sha256 in `data/js4_day2/SOURCE.json`. The controlled-failure trigger and
  recovery batches are SEEDED (labelled in their file names).
- **CONSTRUCTED**: made up for a test, never a real posting. The evaluation postings in
  `eval/CONSTRUCTED_*.json`, the escalation case (`runs/H_escalation_CONSTRUCTED/`), the
  fingerprint-change batch (`runs/G_fingerprint_change_CONSTRUCTED/`) and all test fixtures. Their
  URL checks are CONSTRUCTED too (no request was sent).
- **Live**: fetched by JS5 on 2026-12-14 UTC: the listing in `runs/L_20261214T005759Z/raw/` and the
  4 posting-page checks in `runs/F_controlled_failure/`.

The two real postings that the evaluation labels keyword_only (8204554, 8212114) were also read by
Meena: [notes/eye_check_2026-12-13.md](notes/eye_check_2026-12-13.md). The labels in
`eval/eval_set.json` were not edited.

## Deliverables

| Deliverable | Where |
|---|---|
| Approval contract | [APPROVAL.md](APPROVAL.md) (sections 1-6 and amendments AM1-AM4) |
| Gate code | [src/gate.py](src/gate.py), [src/fingerprint.py](src/fingerprint.py), [src/proposal.py](src/proposal.py), [scripts/approve.py](scripts/approve.py) |
| Gate tests | [tests/test_gate.py](tests/test_gate.py), [tests/test_controlled_failure.py](tests/test_controlled_failure.py), [tests/test_live_tools.py](tests/test_live_tools.py), [tests/test_check_claims.py](tests/test_check_claims.py) |
| Register | [REGISTER.md](REGISTER.md) (written by Meena) |
| Controlled failure | [CONTROLLED_FAILURE.md](CONTROLLED_FAILURE.md) and [runs/F_controlled_failure.txt](runs/F_controlled_failure.txt) |
| Claims | [CLAIMS.md](CLAIMS.md), generated from [claims/claims.json](claims/claims.json) |
| Packet (ten documents) | [packet/01_brief.md](packet/01_brief.md) to [packet/10_transfer_reflection.md](packet/10_transfer_reflection.md) |
| Audit note | [AUDIT_NOTE.md](AUDIT_NOTE.md) (written by Meena) |
| Decision | [DECISION.md](DECISION.md) (written by Meena) |
| Sign-off | [SIGNOFF.md](SIGNOFF.md) (written by Meena) |
| Sources | [SOURCES.md](SOURCES.md) |
| Frictional log | [FRICTIONAL.md](FRICTIONAL.md) (written by Meena) |
