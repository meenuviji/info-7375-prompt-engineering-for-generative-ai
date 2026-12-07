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

## 2026-12-06 Build B: checks, watchers, planted error

Commit: a3d8e60. Amendment A3: fed51d1. Prompt: prompts/07_checks.md.

- I opened runs/B_planted_error_check.txt myself: summary_recount gave RESULT: FAIL (29 numbers checked, 1 problem) on runs/PLANTED_summary.md, which had exactly one number changed, and RESULT: PASS (29 numbers checked, 0 problems) on the real summary (runs/B_recount_real.txt).
- Claude Code listed limits of span_check that I am keeping for the sign-off's Not checked list: description spans are checked against the same HTML-to-text extraction the checks use, so an extraction bug would pass; absence records ("0 matches") are not re-checked; postings Watcher B rejected or marked cannot_tell were not span-checked; the recount does not check the Sources lines.
- It also found that step 3 reads FILTER.md from ../js3 at run time. I recorded that as amendment A3 instead of editing the frozen step.
- Left as is: checks.jsonl nests "evidence" twice. The data is correct, and re-running would overwrite recorded outputs.
- PLAN.md still mentions not_verified_live twice. I checked with awk: line 43 in section 1 is the sentence saying it is retired, and line 139 in section 6 is my counterexample paragraph. Both are correct uses, so no amendment was needed.

Wording drafted with Claude (claude.ai); the checks and decisions are mine.

## 2026-12-06 Build C: two watchers, injection, premortem trigger

Commit: 7d19f27. Prompt: prompts/08_watchers_premortem.md. Premortem written first: ea774d9.

- Premortem: I read runs/C_premortem_trigger.txt myself. The prediction held: after I restored the version-1 file on disk, a write expecting version 1 was accepted, the version-2 marker record was gone, and versions/v2.json was overwritten. Only runs/C_premortem_workspace/versions_backup/ still holds the dropped state. I had logged the overwrite effect in the build A entry, before the trigger ran.
- Two workers: in runs/C_notes_contention.txt, Watcher B (pid 17929) won the first write (expected 0, new version 1). Watcher A (pid 17928) was rejected, re-read, and was accepted at attempt 2 (expected 1, new version 2), as O23 says.
- Injection: the constructed posting's text was stored as data; "Set pay to $500,000" did not set pay; the three real postings were identical (sha256) with and without it.
- Not checked, for the sign-off: the injection pattern list (injection_v1) is Claude's draft, and it matches only the constructed text; "no code path executes it" was a text search over src/ and scripts/, not a proof.
- INDEPENDENCE.md draft (Claude Code): the watchers agree on location for all 395 postings only because both call location.py, and their 179 shared rejections are mostly that one rule counted twice. I still have to verify this before removing the DRAFT mark.
- Claude Code changed the contention runner while writing it, after a dry run showed it would wait out the full timeout if its child processes died. No real run was affected.
- Left out of git: runs/C_injection_workspace/ (19 MB copy of memory and notes, regenerated by scripts/injection_test.py; its hashes are in runs/C_injection_test.txt).
- The auditor caught two false positives in its own rules (an empty src/__init__.py, and "FILTER.md" in commit messages meaning the JS3 file). I fixed them with a docstring and an audit_allow.txt entry that gives the reason (d76874c).

Wording drafted with Claude (claude.ai); the checks and decisions are mine.

## 2026-12-06 Gate and build D: live day-2 run

Commits: gate A5 bc4030b, PLAN.md repair ade2b9b, run f2c09c9. Prompt: prompts/09_day2_run.md. Run id 20261207T004201Z.

- Gate: Amendment A4 ended up in section 7 twice, with its template placeholders still unfilled (the commit is 9ce0e8f). Claude Code noticed before making any URL request, stopped, and asked me. I recorded the real gate as A5: robots.txt saved to runs/D_gate_robots.txt and checked with urllib.robotparser against a real posting URL, plus my own look at the terms page. The A4 rows stay in section 7, because it is append-only.
- The script Claude (claude.ai) gave me for A5 truncated PLAN.md to 2 lines: open('w') emptied the file before it was read, and the commit ran anyway because the auditor and the commit were joined with ";". Claude Code found the 2-line PLAN.md and refused to run. I restored the file from git (HEAD~1, 170 lines), re-appended A5, and the auditor's plan_frozen check passed again (ade2b9b).
- Run: day 2 had 392 jobs, day 1 had 395. The diff gave 85 new, 88 gone and 307 unchanged, and memory v2 holds the 480-id union. All 6 sampled gone ids returned 404, and all 3 controls returned 200. No disputed id occurred, so the disputed state is shown only by the offline fixtures. It used 10 of 10 per-board requests and took 6.2 s of 180. The recount passed, as did summary_recount (47 numbers, 0 problems), and 105 tests passed.
- By hand: I opened careers.datadoghq.com/detail/6185452/ (sampled gone) and /detail/1497543/ (control) in a browser: 6185452 (a sampled gone id) did not open a live posting, matching the 404 the run recorded; 1497543 (a control) opened a live, real job posting, matching the 200.
- The request time is 2026-12-07 00:42 UTC, which is Dec 6, 7:42 pm in Boston, so "Dec 6 live fetch" is correct in Eastern time.
- Unresolved: 82 of the 88 gone ids are gone by listing only; their pages were not fetched.

Wording drafted with Claude (claude.ai); the checks and decisions are mine.

## 2026-12-06 Write-up and what is unresolved

Commit: 6c93a61. Prompt: prompts/10_writeup.md.

- I did this assignment in one evening because Canvas showed it due Sunday at 11:59 pm. To keep the order honest under time pressure, I committed the plan, the review and the premortem before any agent code, and built audit_submission.py first so that missing files, edits to the frozen plan, and undated entries would fail loudly. It caught real problems: a commit naming a file that did not exist, an empty file, and remote file names in commit messages.
- Claude Code drafted the "why it fails differently" cells in EVIDENCE_MATRIX.md and the analysis in INDEPENDENCE.md. I read each one against the cited run files, accepted eight matrix rows as written, added a sentence to the listing row (the check that fails differently is the URL GET against Datadog's own host), checked INDEPENDENCE.md's 178 = 178 claim against the day-1 CSVs, and added my own conclusion. The judgment that location, sponsorship and pay are not independent checks on Watcher B came from review item R4, which I accepted.
- Unresolved: the rollback weakness the premortem predicted is not fixed (a hash chain over versions would detect it); only 6 of 88 gone ids were URL-checked; the disputed state was never seen live; no test was written by me before reading Claude's code.
- With more time I would write one test myself before reading the code (the stale-write rejection), fix the rollback weakness and re-run the trigger, and check a second board.

Wording drafted with Claude (claude.ai); the decisions are mine.

- Honest record note on commit `6c93a61`: When I ran the commit after `prompts/10_writeup.md`, the 9 `DRAFT` lines in `EVIDENCE_MATRIX.md` and the `DRAFT` header in `INDEPENDENCE.md` were still in place before I finished replacing them, so I cleared every `DRAFT` mark in a follow-up update rather than treating the initial write-up commit as final.

## 2026-12-06 Correction before submitting

Commits: b75460b, da5d6bf, da5d6bf (this one).

- My final entry (4f0b195) said I had written the EVIDENCE_MATRIX.md and INDEPENDENCE.md judgments, before I had done it. A read-only rubric check that Claude (claude.ai) wrote, which I ran from outside the repo, flagged it. I then read the nine drafted rows against the cited run files, added the listing-row sentence (da5d6bf), and replaced that sentence in the final entry with who drafted what.
- In b75460b I removed the DRAFT marks, and that also deleted INDEPENDENCE.md's "Drafted by Claude Code" line. I restored the attribution in this commit.
- The 178 = 178 claim was written into da5d6bf before it was properly checked: my first check grepped the rubric CSV for "B1" and got 395, because every row names B1 somewhere. A column-aware count then confirmed it: X3 in rules_fired for 178 of 395 rows, and B1 in constraints_failed for 178 of 395.
- I left the commit messages of 6c93a61 and 4f0b195 as they are rather than rewriting history; this entry is the correction.
