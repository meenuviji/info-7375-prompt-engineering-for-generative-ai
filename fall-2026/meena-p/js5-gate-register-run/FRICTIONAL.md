# FRICTIONAL.md: honest log, Job-Search Agent 5 (Meena Periasamy)

## 2026-12-13: the APPROVAL.md commit was run by Claude Code (745be8d)

What happened: I pasted the commit block into Claude Code instead of Terminal, so Claude Code ran the commit for APPROVAL.md. Git shows me as the author, with no Co-Authored-By line (notes/03_fixes_facts.md item 1).

What I did / learned: Even though the commit has my name, I was not the one who executed it. I wanted to document this clearly. I need to be more careful about which terminal I am using, especially when I have Claude Code and Terminal open at the same time.

## 2026-12-13: read-only git commands during prompts/01_auditor.md (b10b7ce)

What happened: My rule said no git commands except inside the tests' temporary repositories, but the same prompt asked Claude Code to run audit_submission.py, which runs read-only git commands on this repository. Which git commands Claude Code typed directly is not recorded (notes/03_fixes_facts.md item 2; auditor commit b10b7ce). My instructions contradicted each other.

What I did / learned: I did not consider that the auditor itself uses Git commands when I gave Claude this restriction. I need to understand what the scripts do before asking an agent to run them. Just telling Claude not to do something is also different from actually restricting its permissions.

## 2026-12-13: commit message 719ac9a reworded to cba7243 before the first push

What happened: The message named approve.py without its folder (auditor FAIL commit_named_paths) and said 2 cases got through when 3 did. Same tree; only the message changed (notes/03_fixes_facts.md item 4).

What I did / learned: I accepted the correction to the file path and the number of cases. No code was changed. I need to check the actual results before committing a message instead of assuming the generated commit message is accurate.

## 2026-12-13: batch_index was not in the fingerprint (fixed in cba7243)

What happened: Claude Code reported in its prompts/02_gate.md report that a saved batch could be relabelled to another batch number and keep its approval, and fixed it with a test. The test is at tests/test_gate.py:252, and the change is recorded in APPROVAL.md AM1.

What I did / learned: I accepted this fix because changing the batch number should not allow someone to reuse an existing approval. I had originally focused more on the posting details than the batch itself. I now understand why batch_index and batch_count also need to be part of the fingerprint.

## 2026-12-13: my guess about constructed-auth-3 was wrong (22f48c4)

What happened: I predicted Watcher B would mark it cannot_tell. It actually came out not_stated, so B2 passed it (runs/E_eval_split.txt, commit 22f48c4).

What I did / learned: My assumption was wrong. The restriction was there in the job description, but the agent did not recognize it. This is especially important to me because work authorization matters in my own job search. I cannot assume that not_stated means there are no restrictions.

## 2026-12-13: a Claude (claude.ai) probe overcounted: "392 of 392" (rejected, 22f48c4)

What happened: Claude's regex matched "citizenship" in the equal-opportunity sentence of every posting. The number was replaced by runs/E_auth_wording_real.txt (1 hit outside that sentence, 0 instances of the gap). It is the orphan claim removed in CLAIMS.md.

What I did / learned: Claude identified in its next reply that its regex had matched the equal-opportunity sentence. I did not use the number and used the narrower record (runs/E_auth_wording_real.txt, commit 22f48c4) instead. This made me realize that finding a keyword in a job description does not necessarily mean we have found the information we were looking for. The context matters.

## 2026-12-13: I retyped APPROVAL.md with `cat >` and nearly rewrote my decisions

What happened: My retyped version changed sections 1-6 in wording and format (capitals, punctuation, line breaks, title). It was restored from the committed text (745be8d, unchanged through 22f48c4); only the amendments were appended (5ffc649, 94 lines added, 0 deleted).

What I did / learned: I restored the original version and kept the amendments separate. I understood why I should not rewrite the original approval document after building the gate, even if I am only trying to improve the wording. The original document should show what I decided before the implementation.

## 2026-12-13: I typed the live-run command into Claude Code (auto mode) instead of Terminal (11063f9)

What happened: I typed the live-run command at Claude Code's prompt (auto mode on) instead of Terminal. When I pasted the screen to Claude (claude.ai) at 19:55, Claude flagged it before I sent it; I cleared it and ran the live run myself in Terminal (runs/L_20261214T005759Z/LIVE_RUN.txt, commit 11063f9). A second run in Terminal was refused because runs/live_latest.json existed ("Nothing sent, nothing written").

What I did / learned: I followed Claude's warning and cleared the command. I then ran it myself in Terminal. I also saw why preventing duplicate runs is useful, especially when I am copying and pasting multiple commands. I need to pay more attention before executing commands.

## 2026-12-13: the recovery step differs from my prediction (a143635, 11063f9)

What happened: CONTROLLED_FAILURE.md (a143635) said I would approve the rebuilt batch, but APPROVAL.md AM4 says a SEEDED batch is never approved (runs/F_controlled_failure.txt, commit 11063f9).

What I did / learned: I decided not to approve the recovery batch. Removing the closed postings does not mean the remaining jobs are suitable for Jordan Lee. They were selected for testing and did not go through the watchers. I would rather keep the approval rule than approve something just because I originally predicted I would.

## 2026-12-13: a long one-line command broke when pasted (check after 11063f9)

What happened: A long one-line `for` loop to check packet/05_gates.md got cut off when pasted and left the shell waiting at `cmdand for if>`. Ctrl+C cleared it; nothing ran. Running the checks individually worked, and all 7 verdict rows matched their records.

What I did / learned: I used separate grep commands instead. It was easier for me to understand what each command was checking and see the output. I prefer smaller commands when I am manually verifying something.

## 2026-12-13: what is unresolved (records up to commit 11063f9)

- **Filtering:** Watcher A rejected all 405 live postings, while Watcher B would have kept 211. I do not know how many suitable jobs Watcher A might have rejected. Skipping everything does not necessarily mean the filter is good.

- **Work authorization:** constructed-auth-3 passed because the agent did not recognize the citizenship and permanent-residency restrictions. We did not find this specific gap in the narrower check of the real Dec 6 postings, but that does not mean the problem cannot happen with real jobs.

- **Location:** constructed-fool-3 passed because src/location.py counts a capitalised "US" anywhere in the location text as a US signal. This was a rule I chose in JS3 FILTER.md X3. "London, UK (US-friendly hours)" passed because of this rule. Fixing it would require changing the frozen filter and evaluating it again.

- **Keyword matching:** constructed-keyword-1 was an event coordinator role that passed because of the data engineering keyword. The title matching does not always reflect what the job actually involves.

- **Approval expiry:** The newer-run expiry condition in APPROVAL.md does not recognize live runs (prompts/04_live_tools.md report). This has not been fixed.

- **Human approval:** My name is recorded in the approval file, but this does not prove that I was the person who entered it. I have not verified a tamper-resistant way of authenticating the approver.

- **URL checking:** The controlled failure caught two closed postings returning 404. However, a 200 page whose closure wording is outside config/markers_v1.json would be marked open. This case was not tested live.

- **Usefulness for my job search:** The live run did not produce any real proposals. The successful approval demonstration was done using a CONSTRUCTED posting. I cannot say that the agent has successfully found a suitable real job.

Overall, I learned that passing tests does not mean the entire agent is reliable. Some parts worked as expected, while others showed problems that I did not consider initially.

I also learned that I need to be clear about which problems I found myself and which ones Claude found. In several cases, Claude identified the issue and I accepted the correction. That is different from finding the issue independently.

My decision is still NARROW. I would use the agent to collect job postings and check URLs, but I would not depend on it to decide which jobs I should apply for yet.

## 2026-12-13: Claude Code ran the R2/R6 fix pass in auto mode (40d853e)

What happened: I pasted prompts/06_claims_fixes.md into Claude Code with auto mode on, although I meant to approve each command. Claude Code reported that it stayed inside the prompt's rules; I checked afterwards that git status showed only the ten allowed files before committing 40d853e. It also changed scripts/check_claims.py so that --claims-md may replace CLAIMS.md, and said so in its report.

What I did / learned: What I did: I checked the evaluation set, the test count and the live-run date myself in Terminal instead of simply accepting Claude's review findings.

## 2026-12-13: editing AUDIT_NOTE.md in TextEdit changed my committed predictions (57286bf)

What happened: I opened AUDIT_NOTE.md directly in TextEdit while filling in sections 2-4, and git then showed the title and all five prediction lines as changed. I restored the file from commit 1c4f353 and added sections 2-4 with a script that refuses to run if section 1 differs (57286bf: 109 lines added, 3 deleted, only the placeholders).

What I did / learned: What I learned: I initially focused on the high skip rate and the passing tests, but after reviewing the results, I realized that neither proves the agent can find suitable jobs, especially when all 190 labelled evaluation cases expect a skip.
