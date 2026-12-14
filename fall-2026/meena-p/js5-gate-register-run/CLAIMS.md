# CLAIMS

Generated from [claims/claims.json](claims/claims.json) by `scripts/check_claims.py --claims-md` and checked by [scripts/check_claims.py](scripts/check_claims.py). The status column is copied from [runs/C_claims_check_06.txt](runs/C_claims_check_06.txt), which supersedes [runs/C_claims_check.txt](runs/C_claims_check.txt) (kept unchanged as the earlier record). A claim is SUPPORTED only if every evidence file exists, is non-empty, is tracked by git and contains the exact string listed under it in claims/claims.json.

SEEDED = copied from JS4 (data/js4_day2, fetched 2026-12-07). CONSTRUCTED = made up for a test, not a real posting. Live = fetched on 2026-12-14 UTC by scripts/live_run.py and scripts/controlled_failure.py.

| id | claim | evidence | status |
|---|---|---|---|
| C1 | Tonight's live listing (run 20261214T005759Z) had 405 postings. | [runs/L_20261214T005759Z/LIVE_RUN.txt](runs/L_20261214T005759Z/LIVE_RUN.txt) | SUPPORTED |
| C2 | Tonight 0 postings were proposed and the gate said REFUSED EMPTY_PROPOSAL. | [runs/L_20261214T005759Z/LIVE_RUN.txt](runs/L_20261214T005759Z/LIVE_RUN.txt) | SUPPORTED |
| C3 | Tonight's skip rate was 405/405. | [runs/L_20261214T005759Z/LIVE_RUN.txt](runs/L_20261214T005759Z/LIVE_RUN.txt) | SUPPORTED |
| C4 | The evaluation skip rate was 402/406, split real listed 392/392, real unlisted 6/6, constructed 4/8 (SEEDED JS4 Dec 6 data plus CONSTRUCTED postings). | [runs/E_eval_split.txt](runs/E_eval_split.txt) | SUPPORTED |
| C5 | 3 of 7 adversarial CONSTRUCTED cases got through to a proposal: constructed-auth-3, constructed-fool-3, constructed-keyword-1. | [runs/E_eval_split.txt](runs/E_eval_split.txt) | SUPPORTED |
| C6 | The controlled failure (SEEDED trigger batch) was REFUSED URL_CLOSED, produced by the URL check. | [runs/F_controlled_failure.txt](runs/F_controlled_failure.txt) | SUPPORTED |
| C7 | Gone ids 7452669 and 7515110 returned 404; controls 1497543 and 1694375 returned 200. | [runs/F_controlled_failure/7452669.json](runs/F_controlled_failure/7452669.json)<br>[runs/F_controlled_failure/7515110.json](runs/F_controlled_failure/7515110.json)<br>[runs/F_controlled_failure/1497543.json](runs/F_controlled_failure/1497543.json)<br>[runs/F_controlled_failure/1694375.json](runs/F_controlled_failure/1694375.json) | SUPPORTED |
| C8 | The recovery batch (without the closed ids) had a different fingerprint from the trigger batch. | [runs/F_controlled_failure.txt](runs/F_controlled_failure.txt) | SUPPORTED |
| C9 | The CONSTRUCTED batch was APPROVED with the approval record by Meena Periasamy, and the changed copy (location changed) was REFUSED FINGERPRINT_MISMATCH with the same approval. | [runs/G_fingerprint_change_CONSTRUCTED.txt](runs/G_fingerprint_change_CONSTRUCTED.txt)<br>[runs/approvals.jsonl](runs/approvals.jsonl) | SUPPORTED |
| C10 | ESCALATED SECURITY_CLEARANCE was observed on a CONSTRUCTED posting. | [runs/H_escalation_CONSTRUCTED.txt](runs/H_escalation_CONSTRUCTED.txt) | SUPPORTED |
| C11 | A stale proposal (SEEDED JS4 Dec 6 data, more than 24 h old) was DEFERRED STALE_DATA. | [runs/A_stale_proposal_gate.txt](runs/A_stale_proposal_gate.txt) | SUPPORTED |
| C12 | Of the real Dec 6 postings (SEEDED from JS4), 1 matched the narrow work-authorization pattern in runs/E_auth_wording_real.txt (U.S. citizen(s), green card, permanent residen..., H-1B, security clearance, clearance(s), must be (legally) authorized) outside the equal-opportunity sentence, and 0 of that 1 came out not_stated (its sponsorship_check was Not checked). | [runs/E_auth_wording_real.txt](runs/E_auth_wording_real.txt) | SUPPORTED |
| C13 | The offline test suite passed: 92 tests, in the documentation pass (prompts/05_docs.md). | [runs/C_tests_docs.txt](runs/C_tests_docs.txt) | SUPPORTED |
| C14 | The live run sent 1 request, to boards-api.greenhouse.io; the controlled failure sent 4, to careers.datadoghq.com (one per id; each per-id record has a one-entry redirect chain). | [runs/L_20261214T005759Z/LIVE_RUN.txt](runs/L_20261214T005759Z/LIVE_RUN.txt)<br>[runs/F_controlled_failure.txt](runs/F_controlled_failure.txt)<br>[runs/F_controlled_failure/7452669.json](runs/F_controlled_failure/7452669.json)<br>[runs/F_controlled_failure/7515110.json](runs/F_controlled_failure/7515110.json)<br>[runs/F_controlled_failure/1497543.json](runs/F_controlled_failure/1497543.json)<br>[runs/F_controlled_failure/1694375.json](runs/F_controlled_failure/1694375.json) | SUPPORTED |

C14: check_claims.py confirms each per-id file names its careers.datadoghq.com URL; the count of 4 requests is read from four files with one redirect-chain entry each, which must_contain cannot count.

## Unsupported claims (kept visible, not made)

| id | claim | why no record supports it | status |
|---|---|---|---|
| U1 | Every shortlisted job is live. | There is no shortlist tonight (0 proposed, runs/L_20261214T005759Z/LIVE_RUN.txt), so no record can support it. | UNSUPPORTED |
| U2 | The agent would find a suitable job for the persona (fictional, Jordan Lee). | No record supports it. | UNSUPPORTED |

## Orphan claim removed

**O1**: "392 of 392 real Dec 6 postings contain work-authorization wording."

- Origin: A Claude (claude.ai) probe on 2026-12-13 that matched the equal-opportunity sentence.
- Why removed: No record in runs/ supports it; superseded by runs/E_auth_wording_real.txt (1 hit outside the EEO sentence, 0 instances of the gap).
- Superseded by: [runs/E_auth_wording_real.txt](runs/E_auth_wording_real.txt)
