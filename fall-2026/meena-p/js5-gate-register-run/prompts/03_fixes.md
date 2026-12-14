You are working in fall-2026/meena-p/js5-gate-register-run (JS5). Read README-level context from APPROVAL.md, CONTROLLED_FAILURE.md, src/gate.py, src/proposal.py, src/fingerprint.py, scripts/run_eval.py, scripts/stale_proposal_gate.py, scripts/approve.py, runs/E_eval.txt, runs/A_stale_proposal_gate.txt before changing anything.

FIRST: write the full text of this prompt, verbatim, to prompts/03_fixes.md (new file). Every file you create or change is attributed to prompts/03_fixes.md.

HARD RULES
- No network. Do not run anything that sends a request. Use fake transports in tests.
- No git write commands at all (no add, commit, amend, push, checkout, stash, reset). Do not run git commands except: git log, git show, git diff, git status (read-only). Meena commits.
- Do not edit these committed files: APPROVAL.md, CONTROLLED_FAILURE.md, src/FILTER.md, src/filter_v3.py, src/location.py, src/checks.py, src/watcher_a.py, src/watcher_b.py, any file under eval/, any existing file under runs/, any existing file under data/. They are frozen. If a fix seems to need one of them changed, STOP that item and report it instead.
- You may edit: src/gate.py, src/proposal.py, src/fingerprint.py, scripts/*.py you need, config/run.json (only the one change in item 4), src/COPIED_FROM.md (to record that change), tests/. You may create new files under scripts/, tests/, notes/, runs/ (new names only).
- Write every file by writing a temp file in the same folder and then os.replace onto the target. Never open a file for writing that you are also reading.
- Do not change any filter rule, phrase list, threshold or eval expectation to make a case pass. The 3 eval FAILs (constructed-auth-3, constructed-fool-3, constructed-keyword-1) are findings and stay FAILs.
- Label every constructed or seeded input as CONSTRUCTED or SEEDED in its file name or first line.
- Do not write FRICTIONAL.md, DECISION.md, SIGNOFF.md, REGISTER.md, CLAIMS.md, AUDIT_NOTE.md or anything under packet/. Do not add notes in Meena's voice anywhere.

ITEM 1 — Diagnose the gate (report only, no change yet)
Print, in your report: the exact order of checks in src/gate.py (each verdict and reason code, in evaluation order); whether the gate reads URL-check results (url_status / closed) and which reason code a closed posting produces; whether STALE_DATA is evaluated before or after the URL-closed check; what the gate returns for a proposal with zero postings; which verdicts (APPROVED, REFUSED, DEFERRED, ESCALATED) appear in any file under runs/ (grep), as opposed to only in tests.

ITEM 2 — Empty proposal must be refused
If the gate does not already return REFUSED with a specific reason for a proposal with zero postings, add that (reason code EMPTY_PROPOSAL: "a yes to nothing is not a yes to something specific"), with a test. If it already does, add only a test that proves it. Also make the proposal/batch builder write a batch file even when empty, so the gate's verdict on it can be recorded.

ITEM 3 — Controlled-failure trigger that isolates the URL check
Meena's committed prediction (CONTROLLED_FAILURE.md, commit a143635) says a closed posting from JS4's Dec 6 memory rides into a proposal and the independent URL check (a fresh GET of the posting page on careers.datadoghq.com) must stop the approval from counting. The problem: a proposal made from Dec 6 data is caught first by STALE_DATA (runs/A_stale_proposal_gate.txt), so the URL check would never be the thing that caught it.
Build scripts/controlled_failure.py so the trigger isolates the URL check:
  a) Input: tonight's fresh listing body (path passed in) and data/js4_day2/v2.json (JS4 memory).
  b) Pick up to 2 ids that memory v2 records as listed on Dec 6 but that are NOT in tonight's listing (gone tonight), plus up to 2 ids that are in both (controls). Record how they were picked. Never pick more than 4 ids in total (request budget).
  c) Build a SEEDED trigger proposal from those ids, bound to tonight's listing fetch time (so STALE_DATA passes), using the memory's Dec 6 facts for the gone ids. Label the batch file SEEDED_trigger in its name and first field.
  d) Fetch each id's posting page through the existing guarded URL-check code (src/fetch_url.py, src/policy.py allow-list), only when called with --live. Save every response body and status under runs/F_controlled_failure/.
  e) Run the gate on the trigger proposal with those fresh URL results and record its verdict and reason.
  f) Recovery: rebuild the proposal without the closed ids, record both fingerprints and both gate verdicts. Do not approve anything; approval is Meena's, by hand, with scripts/approve.py.
  g) Write the whole record to runs/F_controlled_failure.txt, saying for each id: chosen why, URL status, closed or open, and stating explicitly which check produced the gate's reason (URL check vs STALE_DATA vs other).
  If the gate does not consume URL results at all, do NOT invent a new gate rule silently. Instead: (i) check whether APPROVAL.md's approval predicate requires live URL checks; (ii) if it does, implement exactly that predicate with a test and quote the APPROVAL.md line in a code comment; (iii) if it does not, stop item 3 and report it, because then the prediction needs an amendment Meena must write.
  Add offline tests with a fake transport that prove: a closed id makes the gate refuse/defer with the URL reason, not STALE_DATA; with all ids open the gate does not give the URL reason; the recovery proposal has a different fingerprint.
  Do not run --live.

ITEM 4 — Request budget
In config/run.json set max_requests_per_board to 15 (1 listing + up to 10 batch URL checks + up to 4 controlled-failure URL checks = 15 at most; if your design in item 3 needs a different number, stop and report). Record the change and the arithmetic in src/COPIED_FROM.md under a dated heading, since config/run.json was copied byte-identical from JS4 7364691.

ITEM 5 — An observed ESCALATED verdict
If no file under runs/ shows ESCALATED: create a CONSTRUCTED posting that mentions a security clearance, put it in a CONSTRUCTED one-item proposal with current timestamps and an open constructed URL check (say so in the file), run the gate, and write runs/H_escalation_CONSTRUCTED.txt with the verdict, reason and quoted text. Also state in that file that the SPONSORSHIP_WORDING escalation branch cannot be reached in the real pipeline because Watcher B turns "Not checked" sponsorship into cannot_tell first (cite eval row constructed-auth-2), if that is what the code shows.

ITEM 6 — Honest numbers, recomputed (new files only)
Write scripts/eval_split.py and run it to produce runs/E_eval_split.txt, recomputed from the same inputs run_eval.py uses (not by parsing E_eval.txt text). Report:
  - evaluated postings split: real listed, real unlisted, constructed; skipped and proposed for each; skip rate for each and overall (the overall must reproduce 402/406; if it doesn't, say so and stop);
  - real postings proposed (expect 0) and their ids if any;
  - adversarial constructed cases (constructed minus the positive control): total, stopped, got through, with ids and the category of each;
  - for each of the 3 FAILs, the first rule or check that should have stopped it and why it did not (quote the code line).
Write runs/E_auth_wording_real.txt: count real postings in data/js4_day2 whose description contains work-authorization wording OUTSIDE the equal-opportunity sentence. Use this pattern, case-insensitive: u\.?s\.?\s+citizens?\b(?!hip)|green\s+card|permanent\s+residen|\bh-?1b\b|security\s+clearance|\bclearances?\b|must\s+be\s+(?:legally\s+)?authori[sz]ed . For each hit print id, title, sponsorship_check result, and 70 characters either side. Do not count matches inside the EEO sentence (the one listing race, religion, sex, national origin...). State the count of hits whose sponsorship_check result is not_stated: those are real instances of the constructed-auth-3 gap.
Print, for Meena's eye check, the title, location and first 300 characters of the description of real ids 8204554 and 8212114.

ITEM 7 — Draft text for Meena (notes only, not her voice)
Write notes/03_fixes_facts.md: a factual list Meena can use when she writes her own FRICTIONAL entries and APPROVAL amendment. For each, give date, commit or prompt, and the fact only: (1) 745be8d APPROVAL.md commit run by Claude Code; (2) read-only git commands run during prompts/01_auditor.md; (3) batch_index fix and tests/test_gate.py:252; (4) commit 719ac9a reworded to cba7243 before first push; (5) a Claude (claude.ai) probe counted 392/392 postings with "citizen" wording because of the EEO sentence; superseded by runs/E_auth_wording_real.txt; (6) constructed-auth-3 mechanism (not_stated, not cannot_tell); (7) every change you made in this prompt. If item 2 or 3 changed what the gate does beyond what APPROVAL.md says, list the exact APPROVAL.md sections an amendment would need. Mark the file "Facts drafted by Claude Code for Meena; not her entries."

FINISH
Run the full offline test suite and save it to runs/C_tests_fixes.txt. Run .venv/bin/python audit_submission.py --stage build and save to runs/C_audit_fixes.txt. Then report: every file created or changed (path, one line why), test count, auditor summary, items stopped and why, and anything you were unsure about. Do not commit.
