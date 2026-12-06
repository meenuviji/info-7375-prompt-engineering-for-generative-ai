## 2026-12-06 Recon capture

Commit: 8c3759e. About 5 minutes.

I first tried to save Claude Code's recon report by copying it from the terminal and running pbpaste into recon/recon_report.md. The file came out at 2 lines. I caught it with wc -l, and pbcopy then reported "copied 2 lines". Claude Code redraws its screen, so my copy only grabbed a couple of characters, not the report.

I then asked Claude Code to write its report directly to recon/recon_report.md. That overwrote my 2-line stub, which was fine because there was nothing in it. The file now has 159 lines and is committed in 8c3759e.

Accepted and rejected from Claude:
- Accepted: having Claude Code write the file itself instead of copying from the screen.
- Rejected: I started typing "diff the file against your chat output" to Claude Code and didn't send it. Claude Code has no saved copy of its chat output, only its own context, so it would be checking its memory against its memory. That is not a check.

Unresolved: "verbatim" is Claude Code's claim. I only compared the tail I saw on screen (no Date header, no liveness data, the untracked transcript) with the end of the file. I did not check the whole file.

What the recon changes for JS4:
- JS2 never recorded the HTTP Date header or the request time. Day 1's fetch time is known only from the JS2 ledger, the trace run id and the commit dates, so its provenance label has to say exactly that. In JS4 I will record both on every day-2 fetch.
- Nothing records whether any posting is still open after Nov 10. Liveness has to be checked fresh, and some postings are probably gone after three weeks.
- Datadog's board showed 400 postings on Nov 9, 395 on Nov 10 and 394 on a re-check, and only the 395 bodies are saved. A count is a claim with a time attached, so memory should store "395 as of run X", not just 395.
- The JS3 README says the filter is v3, but FILTER.md at HEAD says v1. My plan has to state which filter version the watchers run.
- git add -A stages changes across the whole repo, not just the current folder. There is an untracked transcript in ../js3-filter-tool-score/transcripts/ that it would have pulled into a JS4 commit. I am using git add -- . from inside this folder instead.

I decided not to change the JS2 or JS3 folders until they are graded, so the posted folders still match what I submitted. That includes the stale READMEs and docstrings the recon found.

Wording of this entry was corrected with Claude's help (claude.ai, 2026-12-06). The events and decisions are mine.

### False Review Commit (`3c16d3f`) & Unguarded `OPEN` Commit (`1dd6159`)

- **What happened:** Local commit `3c16d3f` recorded a review that had not happened yet—`PLAN.md` had not been pasted for review, `review/claude_review_2026-12-06.md` was only a 2-line stub claiming "saved verbatim," and the commit message referenced `REVIEW.md` (which did not exist) and claimed revisions for a counterexample that had not been produced. Separately, commit `1dd6159` committed `PLAN.md` while 32 `OPEN` items were still unresolved because the command joined `grep` and `git commit` with `;` instead of a conditional guard (`if grep ...; then ...; else ...; fi`).
- **What I checked and changed:** Because `3c16d3f` was local and unpushed, I reset it (`git reset HEAD~1`), removed the stub `review/claude_review_2026-12-06.md`, and restored `1dd6159` as the honest pre-review baseline rather than leaving a commit naming missing files or false provenance. I also switched the pre-review commit command to a guarded `if grep -n "OPEN" PLAN.md` check so `PLAN.md` cannot be committed while any `OPEN` placeholder remains.
- **Second mistake, caught by Claude Code:** I ran `git reset HEAD~1` twice, which also removed `1dd6159` (HEAD fell to `5f82e6d`, PLAN.md untracked). Claude Code spotted it from `git reflog` and offered to fix it; I declined and ran `git reset 1dd6159` myself so the history matches this log. My OPEN answers had never actually been appended to DECISIONS.md (a correction script stopped at O5 because the lines did not exist), so I appended all 32 answers with ten corrections from Claude's check of my answers (O5, O9, O10, O19, O23, O25, O28, O30, O31, O32 wording).

## 2026-12-06 Plan review

Review commit: 6724b64. Pre-review plan: 5e19f7f.

- The review came from Claude in claude.ai and is saved in review/claude_review_2026-12-06.md. Copying it with pbpaste failed twice: once I got an empty file, once the file held my own command. I saved it by downloading the file and copying it in with cp, then checked it with wc -l (85 lines) and head -1.
- Claude Code refused to apply the review while REVIEW.md was empty, and kept "Pending review." in the plan instead of making it look reviewed. Accepted.
- My first REVIEW.md had rows that did the opposite of the review item (R4: I aligned Watcher B with checks 5c-5e when the point was that those checks cannot verify B; R11: I added gating to step 2 instead of moving it to step 5a), answered a different question (R9, R14), or accepted an item without applying it (R1, R13). Claude pointed this out and I replaced the rows. My R1 count was also wrong (395 - 9 - 3); the right count is 392 - G.
- I first picked R5 (130 s vs 120 s) as the counterexample, then chose R1, the v1/v2 meaning of "live", because the plan was correct on every edge and still gave a wrong fresh-is-not-true result.
- Rejected from Claude: R13 (relabel day 1). I kept seeded_js2_raw because JS4 rebuilds day 1 from saved bytes rather than fetching it.
- Changed from Claude Code: it put cannot_tell before reject for Watcher B. I reversed that, because a constraint that fails with span evidence is decisive.
- Unresolved: C6. D1 named board #1 (cloudflare), and I chose datadog in O5. The reason is in O5.

Wording drafted with Claude (claude.ai); the events and decisions are mine.

## 2026-12-06 Build A and amendment A1

Build commit: 58605e1. Amendment commit: 3cebaa3. Prompt: prompts/06_memory.md.

- memory v1 holds see memory/seen_postings.json ids from data/day1/. I recomputed the SHA-256 of the day-1 body with shasum and compared it with data/day1/SOURCE.json myself.
- Reopened decision: Claude Code reported that the "v1" filter code (filter.py, X1-X2) does not implement the FILTER.md it was pinned to (f526811d, X1-X5, implemented in filter_v3.py). I checked this myself with grep counts of X1-X5 in FILTER.md, filter.py and filter_v3.py before accepting it. I recorded it as amendment A1 in PLAN.md section 7, without editing the frozen sections; the auditor's plan_frozen check still passed. A1 also answers C1.
- Told Claude Code not to add rollback detection, because PREMORTEM.md (ea774d9) predicts the store cannot detect a file-level rollback. It reported the weakness instead, plus a second effect I had not predicted: after a rollback, the next write overwrites versions/v<N+1>.json, deleting the only copy of the dropped state. I will copy versions/ aside before the trigger.
- Claude Code included a git command in one shell call despite the instruction; it was blocked before running, and it re-ran without it. Noted, not a problem in the result.
- Unresolved: fetch.py does not follow redirects, which R7 needs. That is handled in prompt B.

Wording drafted with Claude (claude.ai); the checks and decisions are mine.
