# AUDIT_NOTE.md (Meena Periasamy)

## 1. My predictions, written 2026-12-13 before the review

What I predict the reviewer will find (3 to 5):

1. I think the reviewer will question why Watcher A rejected all 405 postings in the live run. Even though I met the skip-rate requirement, I have not shown that the agent can find suitable jobs without rejecting too many.

2. I expect the reviewer to point out the three constructed cases that passed the filters incorrectly. The work-authorization, location, and keyword-matching rules still have limitations that could affect a real job search.

3. I think the reviewer will find that the newer-run expiry condition in APPROVAL.md is not fully implemented. This means the gate does not enforce everything I originally specified in my approval document.

4. I expect the reviewer to question whether recording my name in the approval file is enough to establish that I personally approved the proposal. The current implementation does not authenticate my identity.

5. I think the reviewer will question how much the controlled failure and fingerprint demonstration actually prove. The URL check worked for the selected postings, but the successful approval was on a constructed posting, not a real job.

## 2. The review

Claude (claude.ai, Claude Opus 5.5) reviewed the review packet on 2026-12-13 at my request. The review is saved word for word in [review/claude_review_2026-12-13.md](review/claude_review_2026-12-13.md) (sha256 c16c5dfdc65d258f5677ac128f9eaca34b7aab1bd94e6dd41c7d83afe3bc568f, commit 58b26ba). It has 13 findings, R1 to R13. The review states that it is not independent: the same assistant planned many JS5 steps and wrote prompts/03 to 05.

How my predictions (section 1) compare with the findings:

- Predictions the review matched: Predictions 1, 4 and 5 were addressed by R1, R4 and R7. Prediction 2 was partly addressed through R1 and R2. Prediction 3 was addressed indirectly through R10, where the reviewer questioned the evidence supporting the newer-run expiry problem.

- Predictions the review did not raise: The reviewer did not separately investigate the location and keyword-matching failures mentioned in prediction 2. It also did not independently test the newer-run expiry problem or the fingerprint implementation.

- Findings I did not predict: I did not expect the specific issue with C12, the UTC date mismatch, the incomplete terms check, the outdated test count, the incomplete AI attribution, the request-count evidence problem, the lack of direct evidence for the newer-run expiry gap, the distinction between test-only and recorded-run outcomes, the disputed evaluation label, or the presentation issues. The UTC date mismatch was something I had not considered when defining the approval scope.

## 3. My judgment of each finding: genuine or false positive

Each verdict is GENUINE, FALSE POSITIVE, or PARTLY. I have separated the findings I checked myself from the ones I accept based on the available records. I have not marked corrections as completed unless they were actually done.

- **R1, evaluation cannot see wrong rejections.** Verdict: GENUINE.

  My check and reason: I ran the following command in Terminal:

  `grep -o '"expected": *"[a-z_]*"' eval/eval_set.json | sort | uniq -c`

  The output was `190 "expected": "skip"`. All 190 labelled cases have an expected outcome of skip. There are no expected-keep cases in the labelled evaluation set. The separate constructed positive control does not tell me whether the agent can find suitable real jobs. I also know that Watcher A rejected all 405 postings in the live run.

  What I did: I accepted this finding after checking the evaluation set myself. I will include incorrect rejection of suitable real postings as something I have not measured in SIGNOFF.md. Before using the agent for my own search, I would need to manually review some of the rejected postings.

- **R2, C12 broader than its evidence.** Verdict: GENUINE.

  My check and reason: The evidence from runs/E_auth_wording_real.txt says "hits whose sponsorship_check result is not_stated: 0 of 1". This only tells me about the one posting that matched the narrower pattern outside the equal-opportunity sentence. It does not tell me that all the other postings were free of this problem. The pattern itself could have missed other authorization wording.

  What I did: I accepted the finding. C12 needs to be changed to describe the result of the narrow pattern check instead of making a claim about all real postings. I have not confirmed that the claim graph has been updated yet.

- **R3, scope date 2026-12-13 vs fetch_date 2026-12-14.** Verdict: GENUINE.

  My check and reason: I ran the following command in Terminal:

  `grep -o '"fetch_date": "[0-9-]*"' runs/L_20261214T005759Z/LIVE_RUN.txt | head -1`

  The output was `"fetch_date": "2026-12-14"`. The live run happened at 19:57 ET on December 13, but the recorded date was December 14 in UTC. I did not specify the time zone clearly in the original approval scope.

  What I did: I accepted this finding after checking the actual run record. I will keep the original APPROVAL.md unchanged and document the mismatch in SIGNOFF.md. No real proposal was approved during this run, but the difference between the contract and the implementation still needs to be addressed.

- **R4, who can write approvals.** Verdict: GENUINE.

  My check and reason: The approval record contains my name, but that does not prove that I was the person who entered it. The reviewer also pointed out that README.md describes scripts/approve.py as the only writer, while the action-surface map says this is not enforced. I have not independently verified that another process cannot write to approvals.jsonl.

  What I did: I accepted the finding. The documentation needs to explain that the approval process depends on my control over who runs the script. I cannot claim that the gate authenticates my identity or prevents every other process from writing an approval.

- **R5, terms check condition not recorded.** Verdict: GENUINE.

  My check and reason: The terms-check note records the robots.txt and API documentation checks. However, the available record does not establish that the condition about the applicable website terms was satisfied. I also understand that accessing public information and publishing the full content in my repository are two different things.

  What I did: I accepted this as an unresolved verification gap. I will not claim that the website terms or permission to redistribute the raw posting bodies were fully verified without evidence. I need to check this before another live run or further publication of raw data.

- **R6, stale test count (86).** Verdict: PARTLY.

  My check and reason: I ran `tail -1 runs/C_tests_docs.txt` in Terminal. The output showed 92 passed in 9.67 seconds. The earlier count of 86 was correct for the live-tools stage, so it was not a false result. It is just no longer the latest test count.

  What I did: I verified the newer test result myself. I will use the final recorded test count when updating C13 and completing SIGNOFF.md, rather than presenting the earlier count as the final result.

- **R7, URL check never ran on a live proposal.** Verdict: GENUINE.

  My check and reason: The live run had zero proposals and zero posting-page checks. In the controlled failure, four SEEDED postings were checked, with two returning 404 and two returning 200. The URL check worked for those four cases, but the postings were selected for testing and did not go through the normal filtering process.

  What I did: I accepted this limitation. I will keep the controlled-failure result separate from any claim that the entire workflow works on a real proposal. A closed posting returning 200 with wording outside the configured closure markers was also not tested live.

- **R8, SOURCES attribution incomplete.** Verdict: GENUINE.

  My check and reason: I used Claude and Claude Code throughout the project. I also used ChatGPT to help draft and revise APPROVAL.md amendments, CONTROLLED_FAILURE.md, REGISTER.md, DECISION.md, FRICTIONAL.md, AUDIT_NOTE.md, the eye-check note and the terms-check note. Therefore, saying that no other AI tools were used for wording would not be accurate.

  What I did: I accepted the finding. SOURCES.md needs to include these contributions, along with Claude's review of FRICTIONAL.md, the approval amendment preamble correction and this review. I am responsible for understanding and verifying the content, but I should also be clear about where AI helped me write it.

- **R9, C14 evidence says "at most 4".** Verdict: GENUINE.

  My check and reason: The claim checker uses the line "at most 4 ids = at most 4 requests". This describes the maximum number of requests, not necessarily the actual number sent. The controlled-failure record shows four posting IDs with HTTP results, and there are four corresponding per-ID records. However, the upper-bound statement alone is not enough evidence for the exact request count.

  What I did: I accepted the distinction. The claim should use evidence of the actual requests, including the per-ID request records, instead of relying on the maximum allowed count.

- **R10, DECISION cites a prompt report.** Verdict: GENUINE.

  My check and reason: The newer-run expiry issue is currently supported by Claude Code's report in prompts/04_live_tools.md. I have not independently checked the relevant section of src/gate.py or reproduced the issue with a separate test. Claude Code reporting a problem is useful, but it is not the same as me verifying the problem myself.

  What I did: I accepted that stronger evidence is needed. Until I check the code or reproduce the issue, I will describe it as a reported implementation gap rather than an independently verified finding.

- **R11, gate reasons seen only in tests.** Verdict: GENUINE.

  My check and reason: Before the review, I manually checked the seven verdicts in packet/05_gates.md against their corresponding run records using separate grep commands. All seven matched. However, these seven recorded outcomes do not include every reason defined in the gate. Some other reasons were only exercised in offline tests.

  What I did: I accepted that SIGNOFF.md should separate outcomes observed in recorded runs from outcomes observed only in tests. I will also distinguish live, SEEDED and CONSTRUCTED inputs instead of treating them as the same type of evidence.

- **R12, eye-check disagreement not in the numbers.** Verdict: GENUINE.

  My check and reason: In my eye check, I disagreed with the keyword-only label for posting 8212114, Manager II, Engineering - AI DBM. I felt that the AI and engineering keywords were relevant to the actual responsibilities. My reason for rejecting the role was its seniority and managerial responsibilities, not that the keywords were unrelated. The original evaluation label and counts were not changed.

  What I did: I recorded my disagreement in notes/eye_check_2026-12-13.md and kept the original evaluation unchanged. The skip decision remains the same, but the keyword-only category results still include a label I disagree with.

- **R13, presentation.** Verdict: PARTLY.

  My check and reason: CONTROLLED_FAILURE.md contains the original Result placeholder and the completed result that was appended later. I understand why having two Result headings could be confusing, but I also want to preserve the original prediction document. The reviewer identified missing links in the README and packet documents as a separate issue.

  What I did: I decided to preserve the original controlled-failure text. I accepted the missing-link finding and will check the document links after SIGNOFF.md is completed. I have not confirmed that these links have all been corrected yet.

## 4. Gap Account: what a reviewer of this kind could never reach

The reviewer read one text file. It saw no code, no raw records and no screen, and it was the same assistant that helped build the work.

- What only I can know: I know which commands I ran myself, which ones Claude Code ran, which suggestions I accepted and where I used ChatGPT for writing. The reviewer cannot confirm these things just by seeing my name in a commit or approval record. I also know which parts of the implementation I understand and which parts I still need to study.

- What no document can show: A document cannot fully show whether I understood the code when I ran it or whether I was just following instructions. It can record what I did, but it cannot independently prove that I understood every step or personally verified everything I wrote.

- What a reviewer that helped build the work is likely to miss: Claude helped with many of the decisions in this project. Because of this, it might overlook assumptions it made earlier or agree with its own previous suggestions without questioning them enough. The incorrect count of 392 postings is one example of why I should not depend entirely on its interpretation. A reviewer who was not involved in the project might notice different problems.

- What only the real world could test: Whether the agent actually helps me find suitable jobs without making me miss good opportunities. Work authorization is especially important for my own job search. Even if the agent finds no restriction in a job description, that does not guarantee that the employer will accept my situation. I would need more real postings, manual checks and information from employers to understand how useful the agent actually is.

- What I will do about the gaps I can close: I have already checked the expected outcomes in the evaluation set, the newer test count and the UTC date recorded in the live run. I will correct the claims that go beyond their evidence, update the AI attribution and separate the test results from the recorded-run results. I will document the problems I cannot fix before submission. Before using the agent for my own search, I want to manually review some rejected postings and improve the work-authorization and location checks.

My decision remains NARROW. I am more comfortable using the agent to collect and organize information than relying on it to decide which jobs are suitable for me. This review helped me understand the difference between having evidence that a specific check works and having evidence that the entire agent is reliable.
