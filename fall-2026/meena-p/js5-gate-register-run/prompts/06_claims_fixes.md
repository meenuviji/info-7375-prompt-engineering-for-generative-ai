JS5 fix pass for two review findings (R2 and R6 in review/claude_review_2026-12-13.md). Work only in fall-2026/meena-p/js5-gate-register-run.

First, save this whole prompt verbatim as prompts/06_claims_fixes.md (new file; refuse if it exists).

Rules:
- No network requests. Do not run scripts/live_run.py, scripts/controlled_failure.py, scripts/fingerprint_change.py or scripts/approve.py.
- No git commands that write (no add, commit, restore, checkout, reset, push). Read-only git (status, diff, log, show) is allowed, and audit_submission.py may run its own read-only git.
- Do not edit or overwrite any existing file in runs/. New records go in new files only.
- Do not touch APPROVAL.md, AUDIT_NOTE.md, REGISTER.md, DECISION.md, FRICTIONAL.md, CONTROLLED_FAILURE.md, notes/, review/, src/, eval/, data/, config/.
- Write files atomically (temp file, then os.replace).

Fix R2 (claim C12 is broader than its evidence):
1. Read runs/E_auth_wording_real.txt in full. Find the exact pattern or pattern description the probe used and the line that says how many postings it matched outside the equal-opportunity sentence.
2. In claims/claims.json, reword C12 so it states only what the record shows: of the real Dec 6 postings (SEEDED from JS4) matched by that narrow pattern outside the EEO sentence (1 posting), 0 came out not_stated. Name the pattern in the claim. Add a second must_contain string from the record that shows the pattern or the match count. Every must_contain string must appear verbatim in the file.

Fix R6 (C13 and README cite a stale test count):
3. In claims/claims.json, change C13 to cite runs/C_tests_docs.txt and its exact passed line ("92 passed"), and say which pass the record is from (prompts/05_docs.md).
4. In README.md, change the "(86 tests)" line under "What ran" so it gives 86 for runs/C_tests_live_tools.txt and 92 for runs/C_tests_docs.txt. Change nothing else in README.md.

Regenerate and check:
5. Regenerate CLAIMS.md with scripts/check_claims.py --claims-md (the same way it was generated in prompts/05_docs.md).
6. Run scripts/check_claims.py and write its output to a NEW file runs/C_claims_check_06.txt. Do not overwrite runs/C_claims_check.txt.
7. Update the two places that name runs/C_claims_check.txt as the current status source (the CLAIMS.md header line and packet/07_evidence.md) so they point to runs/C_claims_check_06.txt and say it supersedes runs/C_claims_check.txt (kept unchanged as the earlier record). If the --claims-md generator writes the header, change the generator's header text in scripts/check_claims.py minimally and say so.
8. In SOURCES.md, add a row to the "Produced by Claude Code" table for prompts/06_claims_fixes.md listing every file you created or changed. Do not edit any other part of SOURCES.md.
9. Run the offline tests: .venv/bin/python -m pytest -q, output to NEW file runs/C_tests_06.txt. If a test fails because it hard-codes the old C12 or C13 text, stop and report the test name and line; do not edit tests without telling me.
10. Run .venv/bin/python audit_submission.py --stage build, output to NEW file runs/C_audit_06.txt.

Report: the old and new text of C12 and C13, every file created or changed, the summary line of runs/C_claims_check_06.txt, the last line of runs/C_tests_06.txt, and every FAIL line of runs/C_audit_06.txt (or "0 FAIL").
