You are in fall-2026/meena-p/js5-gate-register-run (JS5). FIRST write this prompt verbatim to prompts/05_docs.md (new file).

HARD RULES
- No network. No git commands except log, show, diff, status, rev-parse. Do not commit. Do not run scripts/live_run.py, scripts/controlled_failure.py, scripts/fingerprint_change.py or scripts/approve.py.
- Do not edit any existing file. New files only: README.md, SOURCES.md, CLAIMS.md, claims/claims.json, scripts/check_claims.py, tests/test_check_claims.py, packet/01_brief.md … packet/10_transfer_reflection.md (10 files), runs/C_claims_check.txt, runs/C_tests_docs.txt, runs/C_audit_docs.txt.
- Do NOT write REGISTER.md, DECISION.md, AUDIT_NOTE.md, SIGNOFF.md, FRICTIONAL.md, or anything in Meena's voice. Where SOURCES.md needs Meena's own entries, write a section headed "Written or decided by Meena" listing only file names, no claims about her reasoning.
- Every write: temp file + os.replace. Past tense only for things with an output file under runs/; cite the file. Label SEEDED and CONSTRUCTED inputs as such everywhere.
- Repository links (to JS1-JS4) must be pinned: https://github.com/meenuviji/info-7375-prompt-engineering-for-generative-ai/blob/<40-hex commit>/fall-2026/meena-p/<folder>/<file>. Use 7364691's full 40-hex hash (git rev-parse 7364691) for JS1-JS4 targets, and check each target exists at that commit with git show <hash>:<path> before writing the link. Links to files inside this folder are relative.

Read first: APPROVAL.md, CONTROLLED_FAILURE.md, notes/*.md, prompts/*.md, src/COPIED_FROM.md, runs/E_eval.txt, runs/E_eval_split.txt, runs/E_auth_wording_real.txt, runs/A_stale_proposal_gate.txt, runs/A_stale_proposal_gate_03fixes.txt, runs/H_escalation_CONSTRUCTED.txt, runs/L_20261214T005759Z/LIVE_RUN.txt, runs/F_controlled_failure.txt, runs/G_fingerprint_change_CONSTRUCTED.txt, runs/approvals.jsonl, runs/C_tests_live_tools.txt, audit_submission.py (what it checks), and git log for this folder.

1. claims/claims.json and scripts/check_claims.py (the claim-to-evidence graph)
- claims.json: a list of claims for the final report, each {"id", "claim", "evidence": [{"file", "must_contain"}], "status_expected"}. Include at least these, with the exact strings that appear in the evidence file:
  C1 tonight's live listing had 405 postings (runs/L_20261214T005759Z/LIVE_RUN.txt)
  C2 tonight 0 postings were proposed and the gate said REFUSED EMPTY_PROPOSAL (same file)
  C3 tonight's skip rate was 405/405 (same file)
  C4 the eval skip rate was 402/406, split real listed 392/392, real unlisted 6/6, constructed 4/8 (runs/E_eval_split.txt)
  C5 3 of 7 adversarial constructed cases got through: constructed-auth-3, constructed-fool-3, constructed-keyword-1 (runs/E_eval_split.txt)
  C6 the controlled failure was REFUSED URL_CLOSED, produced by the URL check (runs/F_controlled_failure.txt)
  C7 ids 7452669 and 7515110 returned 404; controls 1497543 and 1694375 returned 200 (same file)
  C8 the recovery batch had a different fingerprint (fingerprints differ: True) (same file)
  C9 the CONSTRUCTED batch was APPROVED with Meena's approval, and the changed copy was REFUSED FINGERPRINT_MISMATCH (runs/G_fingerprint_change_CONSTRUCTED.txt)
  C10 ESCALATED SECURITY_CLEARANCE was observed on a CONSTRUCTED posting (runs/H_escalation_CONSTRUCTED.txt)
  C11 a stale proposal was DEFERRED STALE_DATA (runs/A_stale_proposal_gate.txt)
  C12 0 real Dec 6 postings showed the constructed-auth-3 gap (runs/E_auth_wording_real.txt)
  C13 the offline tests passed (runs/C_tests_live_tools.txt, the count it shows)
  C14 the run sent 1 request to boards-api.greenhouse.io (LIVE_RUN.txt) and the controlled failure 4 to careers.datadoghq.com (runs/F_controlled_failure.txt or its per-id json files)
  U1 (expected UNSUPPORTED) "every shortlisted job is live": there is no shortlist tonight (0 proposed), so no record can support it.
  U2 (expected UNSUPPORTED) "the agent would find a suitable job for the persona": no record supports it.
- Also include, under "removed", the orphan claim O1: "392 of 392 real Dec 6 postings contain work-authorization wording". Origin: a Claude (claude.ai) probe on 2026-12-13 that matched the equal-opportunity sentence; no record in runs/ supports it; superseded by runs/E_auth_wording_real.txt (1 hit outside the EEO sentence, 0 instances of the gap). Mark it removed, with that reason.
- check_claims.py: for each claim, check every evidence file exists, is non-empty, is tracked by git (git ls-files), and contains must_contain; print SUPPORTED or UNSUPPORTED per claim, and list the removed claims with their reason. Exit non-zero if a claim expected SUPPORTED is UNSUPPORTED. Write output to runs/C_claims_check.txt (new file).
- tests/test_check_claims.py: offline tests (a supported claim, a missing file, a wrong string, an untracked file).
- CLAIMS.md: a table claim id, claim, evidence (relative links), status from runs/C_claims_check.txt; a section "Unsupported claims (kept visible, not made)" for U1 and U2; a section "Orphan claim removed" for O1 with its origin and why it was removed. State that CLAIMS.md is generated from claims/claims.json and checked by scripts/check_claims.py.

2. README.md: language (Python 3.12), toolchain (stdlib, requests, pytest; pins in requirements.txt), started from (JS4 7364691 per src/COPIED_FROM.md), exact commands from a fresh clone (venv, pip install, pytest, audit_submission.py --stage build, scripts/check_claims.py, and the live commands with a warning that live_run.py refuses to run again because runs/live_latest.json exists), a "What ran" section in past tense citing each runs/ file, a "Seeded, constructed, live" section, and a deliverables map to: APPROVAL.md, gate code (src/gate.py, src/fingerprint.py, src/proposal.py, scripts/approve.py) and tests, REGISTER.md, CONTROLLED_FAILURE.md + runs/F_controlled_failure.txt, CLAIMS.md, packet/, AUDIT_NOTE.md, DECISION.md, SIGNOFF.md, SOURCES.md, FRICTIONAL.md. The README may name files that do not exist yet (REGISTER.md, DECISION.md, AUDIT_NOTE.md, SIGNOFF.md, FRICTIONAL.md); say "written by Meena" next to them. No real résumé; persona is fictional (Jordan Lee).

3. SOURCES.md: what was started from (JS4 7364691 and, through it, JS2 5312b33 and JS3 ef587a5, per src/COPIED_FROM.md); external sources (Greenhouse public board API for datadog; careers.datadoghq.com posting pages); what Claude Code produced, file by file, per prompts/01-05; what Claude (claude.ai) contributed: the step plans and runbooks, the Claude Code prompts in prompts/03_fixes.md, 04_live_tools.md, 05_docs.md, review of terminal output, the APPROVAL.md amendment and CONTROLLED_FAILURE.md note skeletons (facts only), the review in review/ (when added); and a section "Written or decided by Meena" listing: APPROVAL.md sections 1-6 and the "Why I accept this" text of AM1-AM4, CONTROLLED_FAILURE.md prediction and her sentences in the pre-run note and Result, notes/eye_check_2026-12-13.md, notes/terms_check_2026-12-13.md, the approval in runs/approvals.jsonl, REGISTER.md, DECISION.md, AUDIT_NOTE.md judgments and Gap Account, SIGNOFF.md, FRICTIONAL.md. Leave one line at the end: "Other AI tools used for wording: none" (Meena will correct this line if that is not true).

4. packet/01_brief.md … packet/10_transfer_reflection.md (the ten Chapter 15 documents). Each is short: what it covers, then links to where the work is, with one sentence per link saying what the target shows. Reuse earlier work by pinned links. Mapping:
  01_brief: what the agent does, persona (fictional), board, the night's result; links README.md, JS1 CONTRACT.md, JS3 FILTER.md (pinned).
  02_data_boundary: links REGISTER.md (Meena), config/run.json allow-list, src/policy.py, notes/terms_check_2026-12-13.md.
  03_action_surface_map: a table of every action the code can take (GET listing, GET posting page, write under runs/, append to runs/approvals.jsonl) and every action it cannot (apply, email, message, log in, POST, send a draft), each with the file that enforces it or "not enforced in code, by design absent".
  04_plan: links APPROVAL.md, JS4 PLAN.md and REVIEW.md (pinned).
  05_gates: each gate verdict observed and its record: REFUSED EMPTY_PROPOSAL (LIVE_RUN.txt), REFUSED URL_CLOSED (F), REFUSED FINGERPRINT_MISMATCH and APPROVED (G), DEFERRED STALE_DATA (A_stale_proposal_gate.txt), ESCALATED (H).
  06_premortem: links CONTROLLED_FAILURE.md (prediction at a143635), JS4 PREMORTEM.md (pinned).
  07_evidence: links CLAIMS.md, runs/C_claims_check.txt, runs/E_eval_split.txt.
  08_artifact: the night's artifact is an empty proposal (runs/L_20261214T005759Z/batches/batch_1.json) refused by the gate; plus the CONSTRUCTED approved batch (runs/G_fingerprint_change_CONSTRUCTED/batch_1.json).
  09_audit_note: links AUDIT_NOTE.md (Meena).
  10_transfer_reflection: links DECISION.md (Meena), section "Transfer".
  Every link is a claim: before writing it, confirm the target exists (relative path) or exists at the pinned commit (git show). After writing all ten, list every link and its check result in runs/C_claims_check.txt's last section or a new runs/C_packet_links.txt (new file).

FINISH: run scripts/check_claims.py; run the full test suite to runs/C_tests_docs.txt; run audit_submission.py --stage build to runs/C_audit_docs.txt. Report: files created, claim results (SUPPORTED/UNSUPPORTED counts), packet link check results, test count, auditor summary, anything unsure. Do not commit.
