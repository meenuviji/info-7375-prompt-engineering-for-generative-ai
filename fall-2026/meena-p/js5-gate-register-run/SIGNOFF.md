# SIGNOFF.md: Job-Search Agent 5 (Meena Periasamy, 2026-12-13)

Inputs are labelled throughout. SEEDED means copied from JS4. CONSTRUCTED means made up for a test, not a real posting. Live means fetched by JS5 on 2026-12-14 UTC, which was the evening of 2026-12-13 ET.

## Checked (which property, by which test or record)

- **An approval is bound to the exact batch that was approved.** Checked offline in tests/test_gate.py. Checked in a recorded run on a CONSTRUCTED batch (runs/G_fingerprint_change_CONSTRUCTED.txt): the batch was APPROVED APPROVAL_VALID, then the same approval with one bound field changed was REFUSED FINGERPRINT_MISMATCH.
- **A batch relabelled to a different batch number loses its approval.** Checked by tests/test_gate.py:252 (APPROVAL.md AM1).
- **A batch containing postings identified as closed is refused.** Checked live on a SEEDED trigger batch (runs/F_controlled_failure.txt): REFUSED URL_CLOSED. Two ids returned 404 and two controls returned 200.
- **Data older than 24 hours is deferred.** Checked on SEEDED JS4 data (runs/A_stale_proposal_gate.txt): DEFERRED STALE_DATA.
- **An empty proposal is refused.** Checked on the live run (runs/L_20261214T005759Z/LIVE_RUN.txt): REFUSED EMPTY_PROPOSAL.
- **Security clearance wording can trigger escalation.** Checked on a CONSTRUCTED posting (runs/H_escalation_CONSTRUCTED.txt): ESCALATED SECURITY_CLEARANCE.
- **The recorded requests stayed inside the allow-list and request budget.** The live run sent 1 request, to boards-api.greenhouse.io. The controlled failure sent 4, to careers.datadoghq.com. The allow-list is implemented in src/policy.py.
- **The claim-to-evidence checker produced the expected results.** runs/C_claims_check_06.txt: 14 SUPPORTED, 2 UNSUPPORTED, 1 removed. This checks whether the specified evidence exists, not whether every claim is logically correct.
- **The offline tests pass.** runs/C_tests_06.txt: 92 passed.
- **The repository checks pass.** runs/C_audit_06.txt: 0 FAIL.

## How

- The gate verdicts come from src/gate.py, run on recorded inputs.
- The fingerprints are SHA-256 hashes of canonical JSON (src/fingerprint.py).
- The live requests are recorded with their request time, status and redirect chain.
- Claims are checked by scripts/check_claims.py, which requires an exact string in a git-tracked evidence file.
- I manually ran the live run, the controlled failure and the CONSTRUCTED approval demonstration in Terminal.
- I manually checked the seven recorded gate verdicts in packet/05_gates.md against their corresponding evidence files using grep commands.
- I checked eval/eval_set.json in Terminal and confirmed that all 190 labelled cases expect skip.
- I checked runs/C_tests_docs.txt and confirmed that 92 tests passed in 9.67 seconds.
- I checked the fetch_date in the live-run record and confirmed that it was 2026-12-14.
- Claude Code helped implement the gate and offline tests. I am not claiming that I independently wrote or verified every test.
- I read the review (review/claude_review_2026-12-13.md) and evaluated the findings in AUDIT_NOTE.md section 3, with AI assistance in organizing and drafting my judgments.

## Cleared by (who cleared which gate)

- **CONSTRUCTED batch (fingerprint 51b82704d2e5da1de3ca65a809814b8ff2a4b39fcd6b6a89efbbd43a66cf80b4):** cleared by me, Meena Periasamy, with scripts/approve.py at 2026-12-14T01:03:16Z (runs/approvals.jsonl).
- **SEEDED recovery batch (fingerprint 97d2851b202bc6e3b2c119a0f10245c1b1d037ea0195e9470b1c5a8f77fef62c):** I withheld approval (APPROVAL.md AM4; CONTROLLED_FAILURE.md Result).
- **Live run 20261214T005759Z:** nothing to clear. The proposal was empty.
- **Live requests:** I recorded a conditional GO before the run (notes/terms_check_2026-12-13.md). The record does not establish that all applicable terms were verified.
- **The agent cleared nothing itself.** The only recorded approval was for the CONSTRUCTED demonstration.

## Not checked

- **Wrong rejections on real postings were never measured.** All 190 labelled cases in eval/eval_set.json expect "skip", so the evaluation cannot detect a suitable job being rejected (review R1). Watcher A rejected all 405 live postings, while Watcher B alone would have kept 211.
- **Three adversarial CONSTRUCTED cases got through to a proposal:** constructed-auth-3, constructed-fool-3 and constructed-keyword-1 (runs/E_eval_split.txt). These problems remain unresolved.
- **The "newer run" expiry has a reported implementation gap.** Claude Code reported that the expiry check does not recognize live-run folders (prompts/04_live_tools.md). I have not independently reproduced this issue, and it remains unresolved.
- **The scope date in the contract does not match the recorded run date.** APPROVAL.md section 1 says "fetched on 2026-12-13", but the live run recorded fetch_date 2026-12-14 because the recorded date is in UTC (review R3). I did not specify the time zone clearly in the original contract.
- **The approver is not authenticated.** The gate checks the approver name field. The approval record does not prove the identity of the person who wrote it. I have not verified any mechanism that prevents another process from writing to runs/approvals.jsonl (review R4).
- **The request budget is enforced per script, not per night.** A combined nightly budget has not been verified.
- **The URL check has never run on a live proposal.** Its only live evidence is 4 SEEDED ids. A closed posting that still returns 200, with closure wording outside config/markers_v1.json, was not tested live (review R7).
- **These gate reasons were seen only in tests:** ESCALATED SPONSORSHIP_WORDING, BEYOND_BATCH_LIMIT, OVER_ATTENTION_BUDGET, URL_NOT_CHECKED, URL_CHECK_BEFORE_LISTING, EXPIRED, WRONG_APPROVER (review R11).
- **The terms check went ahead as a "conditional GO".** No record shows which applicable terms pages I read before the run. Permission to redistribute the raw posting bodies has also not been established (review R5).
- **Some wording is still broader than its record.** The removed claim O1 (kept unchanged as history) still says "0 instances of the gap". The record supports only this: of the 1 posting a narrow pattern matched outside the equal-opportunity sentence, 0 came out not_stated (review R2).
- **One evaluation label is disputed.** I disagreed with the keyword-only label for posting 8212114. I would still skip the posting because of its seniority and managerial responsibilities. The original evaluation label and counts remain unchanged (review R12).

## Not claiming

- That the agent finds suitable jobs for Jordan Lee, or for me (U2).
- That every shortlisted job is live. There was no shortlist (U1).
- That the agent can determine real work-authorization eligibility.
- That the agent behaves the same way on other boards or on other nights.
- That passing all the offline tests proves that the entire agent is reliable.
- That the approval gate authenticates my identity.
- That the review was independent of the AI assistant that helped build the project.
- That I independently wrote or verified every part of the implementation.

## Signed or withheld

Decision: SIGNED FOR NARROW USE ONLY.

My reason, in my own words:

I am comfortable using this agent to collect and organize public job information and perform limited URL checks under my supervision. The controlled failure showed that the agent could identify the two closed postings in that test. The fingerprint demonstration also showed that the same approval was refused after a field in the batch changed.

But I do not think this is enough to trust the agent with my actual job search. It rejected all 405 real postings, and I do not know how many suitable jobs it might have missed. I also checked the evaluation set myself and found that all 190 labelled cases expect a skip. So even though the skip rate is high, I cannot say that the filtering is good.

The three constructed cases that got through are also concerning to me, especially the work-authorization case. As an international student, work authorization is an important part of my job search, and I cannot leave that decision entirely to an agent.

I learned that passing tests and having a working agent are not necessarily the same thing. The tests show that certain parts work under certain conditions, but there are still things I have not checked.

I am signing only for narrow, supervised, read-only research within the allowed scope, subject to confirming the applicable access, storage and redistribution terms before further live use. I am not signing for autonomous job selection, applications, communication or work-authorization decisions.

I would rather limit what the agent can do now than trust it with decisions that I have not properly tested.

Meena Periasamy, 2026-12-13