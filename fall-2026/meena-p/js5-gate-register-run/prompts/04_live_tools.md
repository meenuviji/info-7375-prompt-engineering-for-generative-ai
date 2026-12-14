You are in fall-2026/meena-p/js5-gate-register-run (JS5). FIRST write the full text of this prompt, verbatim, to prompts/04_live_tools.md (new file). Everything you create is attributed to prompts/04_live_tools.md.

HARD RULES
- No network in this session. Do not run anything that sends a request. Tests use fake transports. Do NOT run scripts/live_run.py or scripts/controlled_failure.py --live; Meena runs them.
- No git commands except git log, git show, git diff, git status. Meena commits.
- Do not edit: APPROVAL.md, CONTROLLED_FAILURE.md, src/ (any file), scripts/controlled_failure.py, scripts/approve.py, eval/, data/, config/, any existing file under runs/ or notes/.
- New files only: scripts/live_run.py, scripts/fingerprint_change.py, tests/test_live_tools.py, prompts/04_live_tools.md, runs/C_tests_live_tools.txt, runs/C_audit_live_tools.txt.
- Every write: temp file in the target folder, then os.replace. Never overwrite an existing runs/ file or folder; refuse instead.
- Do not approve anything. Do not write in Meena's voice. Do not write FRICTIONAL.md, DECISION.md, SIGNOFF.md, REGISTER.md, CLAIMS.md, AUDIT_NOTE.md, README.md, SOURCES.md or packet/.
- Label every CONSTRUCTED input CONSTRUCTED in its file name or first line.

Read first: APPROVAL.md (sections 1-6 and amendments AM1-AM4), src/proposal.py, src/gate.py, src/fingerprint.py, src/fetch.py, src/fetch_url.py, src/policy.py, config/run.json, scripts/controlled_failure.py, scripts/approve.py, scripts/run_eval.py, eval/CONSTRUCTED_control.json, tests/test_gate.py, tests/test_controlled_failure.py.

BUILD 1: scripts/live_run.py (the live run; Meena runs it)
- Refuse to start if runs/live_latest.json exists.
- run_id = UTC timestamp. One GET of the Greenhouse listing for board datadog with content=true, through src/policy.py's allow-list and the same transport and budget handling the existing code uses (config/run.json). Record request time and the HTTP Date header.
- Save the raw body to runs/L_<run_id>/raw/greenhouse_datadog_attempt1.body.
- Build the proposal with src/proposal.py exactly as scripts/run_eval.py does (Watcher A and Watcher B). URL-check through src/fetch_url.py ONLY the postings kept by both watchers, at most 10 (APPROVAL.md section 6), counting requests against the budget. If none are kept, send no URL requests.
- Write batches with proposal.write_batches to runs/L_<run_id>/batches/ (an empty proposal still gets batch_1.json).
- Gate every batch with no approval yet ("gate before approval") and write runs/L_<run_id>/LIVE_RUN.txt with: request time, Date header, requests per host, listing total, Watcher A counts, Watcher B counts, kept by both, URL results per id, proposed ids with titles, each batch's fingerprint and gate verdict and reason, and tonight's skip rate = skipped/evaluated with the split (listed, kept, proposed). State clearly if the proposal is empty and that the gate said REFUSED EMPTY_PROPOSAL.
- Write runs/live_latest.json (new file): {"run_id": ..., "listing_path": ..., "listing_fetched_at": ...} so the next commands can read them.
- Print the paths written and the exact next command for the controlled failure (scripts/controlled_failure.py --live with --listing, --listing-fetched-at and --run-id filled in from this run).

BUILD 2: scripts/fingerprint_change.py (CONSTRUCTED approval and fingerprint-change demonstration)
Purpose: an observed run showing an approval bound to a fingerprint (APPROVED), and that changing one posting makes that same approval stop counting (REFUSED FINGERPRINT_MISMATCH). Real data gives no proposal, so this uses the CONSTRUCTED positive control constructed-control-1 (eval/CONSTRUCTED_control.json), labelled CONSTRUCTED in every file and line.
- --build: refuse if runs/G_fingerprint_change_CONSTRUCTED/ exists. Build a one-posting CONSTRUCTED listing from constructed-control-1 with listing_fetched_at = now minus 1 minute and a CONSTRUCTED url check result open (no request sent), run it through the real pipeline (both watchers, src/proposal.py), and write runs/G_fingerprint_change_CONSTRUCTED/CONSTRUCTED_listing.body and runs/G_fingerprint_change_CONSTRUCTED/batch_1.json. Print the posting's bound fields, the fingerprint, and the EXACT scripts/approve.py command Meena must type to approve this batch (read approve.py's argparse; do not run it).
- --check: refuse if runs/G_fingerprint_change_CONSTRUCTED.txt exists. (1) Gate batch_1.json with the approval approve.py recorded: expected APPROVED. (2) Write changed_batch_1.json = the same batch with ONE bound field changed (location to "London, United Kingdom"), with its fingerprint recomputed the same way src/proposal.py does; gate it with the SAME approval: expected REFUSED FINGERPRINT_MISMATCH. Write runs/G_fingerprint_change_CONSTRUCTED.txt with both fingerprints, the field changed (old and new value), both verdicts and reasons, and the approval record used. If (1) is not APPROVED, record the actual verdict and reason, do not retry, and say so.

TESTS: tests/test_live_tools.py, offline with fake transports and tmp folders: live_run sends at most the budget; with nothing kept it sends exactly 1 request and records REFUSED EMPTY_PROPOSAL; it refuses when runs/live_latest.json exists; fingerprint_change --build then a test-written approval then --check gives APPROVED then REFUSED FINGERPRINT_MISMATCH; neither script overwrites existing runs.

FINISH: run the full suite to runs/C_tests_live_tools.txt and audit_submission.py --stage build to runs/C_audit_live_tools.txt. Report: files created, test count, auditor summary, anything you were unsure about, and the exact five commands Meena will run, in order: live_run.py; controlled_failure.py --live (with how its arguments come from runs/live_latest.json); fingerprint_change.py --build; the approve.py command; fingerprint_change.py --check. Do not commit.
