# Review of JS5 (Job-Search Agent 5), 2026-12-13

**Reviewer:** Claude (claude.ai, model Claude Opus 5.5), asked by Meena Periasamy on 2026-12-13 (ET).
**Input:** the review packet `js5_review_packet.txt` (77,409 bytes, 813 lines). It is a concatenation of AUDIT_NOTE.md, DECISION.md, REGISTER.md, CONTROLLED_FAILURE.md, APPROVAL.md, CLAIMS.md, README.md, SOURCES.md, FRICTIONAL.md, notes/eye_check_2026-12-13.md, notes/terms_check_2026-12-13.md, packet/01–10, runs/C_claims_check.txt, runs/L_20261214T005759Z/LIVE_RUN.txt and `git log` (HEAD 1c4f353).
**Line numbers** refer to each file as it appears in the packet. Confirm with `grep -n` before acting on them.

**Not independent.** I planned many of the JS5 steps, wrote prompts/03–05 and suggested wording in several of these documents, so I am partly reviewing my own work. One of my own errors is already on record (orphan claim O1). Weigh my "sound" judgments with that in mind.

## Findings

Severity: **High** means a claim or decision in the submission is stronger than its record supports, or a contract and the code disagree without disclosure. **Medium** means a document is inaccurate or incomplete in a way a grader could check. **Low** is presentation or completeness.

### R1 (High): the evaluation cannot see wrong rejections

- **Where:** APPROVAL.md:38 ("A healthy run skips at least half"); CLAIMS.md:12 (C4: real listed 392/392, real unlisted 6/6, constructed 4/8); LIVE_RUN.txt:11 and :13.
- **What:** All 398 real postings in the evaluation count as must-skip. The only case that should be kept appears to be one CONSTRUCTED control: constructed is 8 = 7 adversarial + 1, and "4 not skipped" = 3 that got through + 1 kept. So the skip rate only measures one direction of error. A filter that rejects everything scores perfectly on every real posting. That is what happened tonight: 405/405 skipped, 0 proposed, and the "healthy" bar in APPROVAL.md:38 was met.
- **Why it matters:** DECISION.md:20 says Meena cannot tell whether Watcher A rejected suitable jobs "without independently reviewing those postings". No such review was done, and none of the records can answer the question. The NARROW decision is reasonable, but the evidence for it covers only half the problem.
- **Fix:** Either (a) hand-label a small sample (for example 10) of the 211 postings Watcher B kept as fit or not fit for Jordan Lee, and report how many Watcher A rejected wrongly; or (b) state in SIGNOFF "Not checked" that wrong rejections on real postings were never measured, and that the evaluation has one positive case, which is CONSTRUCTED.
- **Caveat:** I did not open eval/eval_set.json. "One must-keep case" is my inference from the counts. Check it.

### R2 (High): claim C12 is broader than its evidence

- **Where:** CLAIMS.md:20; runs/C_claims_check.txt:39–40 (evidence: "hits whose sponsorship_check result is not_stated: 0 of 1").
- **What:** C12 says "0 real Dec 6 postings showed the constructed-auth-3 gap." The record shows that a narrow pattern found 1 posting with work-authorization wording outside the EEO sentence, and that posting was not `not_stated`. The auth-3 gap is exactly wording that a fixed pattern list does not match. A real posting with such wording would be missed by the probe as well as by the agent, and would not appear in the count.
- **Why it matters:** This is the topic Meena says matters most to her own search (DECISION.md, Reasons, second paragraph). Her own FRICTIONAL.md "Work authorization" bullet is already more careful than the claim.
- **Fix:** Reword C12 in claims/claims.json to something like "Of the 1 real Dec 6 posting matched by the narrow work-authorization pattern outside the EEO sentence, 0 came out not_stated." Then regenerate CLAIMS.md and runs/C_claims_check.txt.

### R3 (High): the contract's scope date and the live run's date disagree, and nothing says so

- **Where:** APPROVAL.md:9 ("fetched on 2026-12-13"); APPROVAL.md section 2 (the scope, including the fetch date, must match); LIVE_RUN.txt:18 (`"fetch_date": "2026-12-14"`).
- **What:** The gate records the fetch date in UTC. The run happened at 19:57 ET on Dec 13, which was already Dec 14 in UTC. By the contract's wording, tonight's run falls outside the approved scope. It does no harm tonight because nothing live was approved. It is still the same kind of gap as the "newer run" expiry: the written contract and the code disagree. This one is not in DECISION, FRICTIONAL or the AUDIT_NOTE predictions.
- **Fix:** Do not edit section 1. Disclose it in SIGNOFF "Not checked" and in AUDIT_NOTE. If you add an amendment, mark it as written after the run.

### R4 (Medium): documents disagree on who can write approvals

- **Where:** README.md:45 ("`scripts/approve.py` is the only writer of runs/approvals.jsonl"); packet/03_action_surface_map.md:10 ("not enforced in code that nothing else writes it"); REGISTER.md:36 ("The agent cannot legitimately authorize its own proposal").
- **What:** The README states a rule as a fact, and packet/03 correctly says the rule is not enforced. REGISTER.md:36 answers "the place it is stopped" with documents and scripts. But approve.py accepts any `--approver` string, and any process can append to approvals.jsonl. The word "legitimately" carries the whole claim.
- **Fix:** Reword README.md:45 as "meant to be the only writer; not enforced in code." In REGISTER.md:36, state what really stops it: "Not stopped in code: the gate checks the approver name field only; it does not authenticate who wrote it."

### R5 (Medium): the terms check is conditional, and nothing records that the condition was met

- **Where:** notes/terms_check_2026-12-13.md:8 ("I will proceed only after confirming that the applicable website terms do not prohibit these requests"); REGISTER.md section 1, rows 1–2.
- **What:** The runs went ahead, but nothing records which terms pages were read, when, or what they said. The note checks robots.txt and the Greenhouse API documentation. It does not cover Datadog's terms of use. It also does not cover a separate question: whether republishing the full 5 MB listing body and the posting-page bodies in a public repository is allowed. Reading a page and redistributing it are different acts.
- **Fix:** Append a dated line recording which terms pages were read (URLs), when, and the conclusion. Decide whether the raw bodies should stay tracked. If they should, say why. I have not read Datadog's or Greenhouse's terms and make no claim about what they allow.

### R6 (Medium): the test count is stale in CLAIMS and README

- **Where:** CLAIMS.md:21 (C13, "86 tests", from runs/C_tests_live_tools.txt); README.md:67.
- **What:** The docs-pass record (runs/C_tests_docs.txt) shows 92 passed, according to the output pasted to me earlier today. I could not see that file in this packet. "The offline test suite passed: 86 tests" is true only of an earlier commit. The final count will change again at Step 23.
- **Fix:** Point C13 at the final test record from Step 23, and name its commit.

### R7 (Medium): the URL check has never run on the path it is meant to guard

- **Where:** LIVE_RUN.txt:11 ("URL checks sent for: 0"); APPROVAL.md AM4; DECISION.md:16.
- **What:** The only live URL checks were on the SEEDED trigger, which skipped the watchers. That is legitimate, because AM4 explains why. But it means the check has never run on a real proposal. Its only live evidence is two 404s and two 200s. A closed posting that still returns 200, or that redirects away, was never exercised live. FRICTIONAL.md "URL checking" says this, but DECISION.md:16 still hands "checking whether individual posting pages remain accessible" to the agent without that qualification.
- **Fix:** In SIGNOFF and DECISION, word it as "checked live on 4 SEEDED ids (2 × 404, 2 × 200); never run on a live proposal; closure on a 200 page untested."

### R8 (Medium): the attribution in SOURCES is incomplete

- **Where:** SOURCES.md:49–53 (contributions by Claude); SOURCES.md:67 ("Other AI tools used for wording: none").
- **What:** The Claude list leaves out three things:
  - my review of the FRICTIONAL.md draft, including the attribution rewording now in that file;
  - my edit to the APPROVAL.md amendment preamble ("unchanged in substance" → "unchanged");
  - this review's influence on AUDIT_NOTE.

  Only Meena can verify line 67. The prose in REGISTER.md, DECISION.md and the APPROVAL "Why I accept this" sections reads in a noticeably different register from FRICTIONAL.md. I am not claiming anything from that. I am pointing out that a grader is likely to test this line. If any other tool (another Claude chat, ChatGPT, Grammarly, an editor's rewrite feature) shaped that wording, line 67 is false.
- **Fix:** Add the three items above. Confirm line 67, or correct it.

### R9 (Low): the evidence for C14 supports "at most 4", not "4"

- **Where:** CLAIMS.md:22; runs/C_claims_check.txt:45 ("at most 4 ids = at most 4 requests").
- **What:** The claim says the controlled failure sent 4 requests. The check string states an upper bound. The note under CLAIMS.md:22 admits this.
- **Fix:** Add an evidence string from runs/F_controlled_failure.txt that states the count of requests actually sent, if one exists. Otherwise reword the claim.

### R10 (Low): DECISION.md cites a prompt report, not a record

- **Where:** DECISION.md:12 and FRICTIONAL.md:73 ("prompts/04_live_tools.md report").
- **What:** The newer-run expiry gap is supported only by Claude Code's report text. There is no record in runs/, and no src/gate.py line is cited.
- **Fix:** Cite the line in src/gate.py that lists the run folders it looks at, or add a short test showing the gap.

### R11 (Low): several gate reasons have been observed only in tests

- **Where:** APPROVAL.md:29 and :41; packet/05_gates.md.
- **What:** These reasons were never produced in a recorded run: ESCALATED SPONSORSHIP_WORDING, DEFERRED for the batch limit or attention budget, URL_NOT_CHECKED, URL_CHECK_BEFORE_LISTING, EXPIRED, WRONG_APPROVER. packet/05 is accurate because it lists only the observed reasons.
- **Fix:** SIGNOFF "Checked" should separate the reasons seen in a run from those seen only in tests.

### R12 (Low): Meena's disagreement in the eye check does not reach the numbers

- **Where:** notes/eye_check_2026-12-13.md:7 (8212114: "a seniority and managerial responsibility mismatch rather than a keyword-only mismatch").
- **What:** The skip is still correct, but its reason label is one she disputes. The per-category counts in E_eval still score it as a keyword_only success.
- **Fix:** One sentence in AUDIT_NOTE or SIGNOFF.

### R13 (Low): presentation

- CONTROLLED_FAILURE.md:16 has a stale "## Result" placeholder above the real result at :29. Leave it, because the file is append-only, but a reader sees two Result headings.
- README.md:106 and :110–112, packet/02:6, packet/09:5 and packet/10:5 name REGISTER, AUDIT_NOTE, DECISION, SIGNOFF and FRICTIONAL as plain text, not links. SIGNOFF.md does not exist yet.
- **Fix:** Link them once SIGNOFF exists, then run `audit_submission.py --stage submit`.

## What I checked and found sound

- AUDIT_NOTE predictions were committed (1c4f353) before this review existed.
- APPROVAL.md sections 1–6 are intact, and AM1–AM4 are appended with "Why" text that engages with each change. AM3's line that a valid empty search result is not a valid approval request is a real distinction.
- SEEDED, CONSTRUCTED and live inputs are labelled the same way across README, CLAIMS, packet/05 and packet/08.
- Unsupported claims (U1, U2) and the removed orphan (O1) are kept visible rather than deleted.
- The decision not to approve the recovery batch (CONTROLLED_FAILURE.md Result) follows from AM4 and is explained, not hidden.
- FRICTIONAL.md separates what Meena found from what Claude or Claude Code found, and each entry has a date and a commit.

## What this review could not reach

I read only the packet. I did not see:
- source code, tests or eval/eval_set.json
- the contents of approvals.jsonl, or the raw bodies
- runs/C_tests_docs.txt
- the GitHub state, or the zip

I cannot verify who typed the approval, whether any terms page was read, or whether line 67 of SOURCES.md is true. Those questions are for Meena's Gap Account.
