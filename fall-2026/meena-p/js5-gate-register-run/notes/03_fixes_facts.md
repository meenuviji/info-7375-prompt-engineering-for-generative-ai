Facts drafted by Claude Code for Meena; not her entries.

# Facts for FRICTIONAL entries and an APPROVAL amendment (prompts/03_fixes.md, 2026-12-13)

Each item: date, commit or prompt, the fact. Where git cannot confirm something, that is said.
Git commands used to check these: `git log`, `git show` (read-only).

1. **745be8d, APPROVAL.md commit.** 2026-12-13 18:33:43 -0500. Subject "JS5: APPROVAL.md written
   before any gate code"; adds `APPROVAL.md` only (41 lines). The prompt for this file says the
   commit was run by Claude Code. Git records author and committer as Meena Periasamy and the
   message has no Co-Authored-By trailer, so git alone does not show who ran it.

2. **Read-only git commands during prompts/01_auditor.md.** That prompt allowed "read-only
   ones inside the tests' own temporary repositories". `audit_submission.py`, which that prompt
   asked to be run with `--stage build`, calls git on this repository (`git -C <root>`) with
   these subcommands: `log`, `ls-files`, `ls-tree`, `merge-base`, `rev-parse`, `show`,
   `status`. All are read-only. The tests in `tests/test_audit_submission.py` run git
   (including write commands such as `commit`) only inside temporary repositories they create.
   Which git commands Claude Code typed during that session is not recorded in this folder;
   Claude Code in this session cannot see that transcript.

3. **batch_index fix.** 2026-12-13, after the prompts/02_gate.md report (weakness 8), included in
   commit cba7243. `src/fingerprint.py` hashes `batch_index` and `batch_count` with the scope and
   postings. Test: `tests/test_gate.py:252`,
   `test_edited_batch_index_in_saved_file_is_refused_as_fingerprint_mismatch` (approves batch 4,
   relabels the saved file as batch 1, gate says REFUSED FINGERPRINT_MISMATCH). APPROVAL.md
   section 3 still says the fingerprint covers "the scope plus the postings".

4. **719ac9a reworded to cba7243.** Both have parent a143635, author time 2026-12-13 18:57:04
   -0500 and the same tree (`git diff --stat 719ac9a cba7243` is empty). Committer time:
   719ac9a 18:57:04, cba7243 18:59:01. Only the message differs: 719ac9a said "2 fooling attempts
   got through (constructed-fool-3 ...; constructed-keyword-1 ...)"; cba7243 says "3 constructed
   cases got through to a proposal" and names constructed-fool-3 (fooling_attempt),
   constructed-keyword-1 (keyword_only) and constructed-auth-3 (authorization_mismatch).
   runs/E_eval.txt lists one fooling attempt through (constructed-fool-3). 719ac9a is not in
   `git log main` or `git log origin/main`; cba7243 is in both. Git does not record when the
   first push happened.

5. **claude.ai probe, "citizen" in 392/392.** The prompt reports that a Claude (claude.ai) probe
   counted 392 of 392 postings with "citizen" wording. Not seen by Claude Code. Recomputed:
   392 of 392 day-2 descriptions contain "citizen" somewhere (runs/E_auth_wording_real.txt);
   the prompt attributes this to the equal-opportunity sentence. With the prompt's pattern
   (which excludes "citizenship") and matches in the EEO sentence not counted, 1 posting hits:
   8328266 "Immigration and Mobility Program Lead", where the words describe the job's work
   (immigration programs), not a requirement on applicants; its sponsorship_check result is
   "Not checked" (Watcher B: cannot_tell). Real hits with result not_stated: 0.
   Superseded by runs/E_auth_wording_real.txt.

6. **constructed-auth-3 mechanism.** Text: "This role is open only to U.S. citizens and green
   card holders; H-1B holders will not be considered." It contains no O12 no_sponsorship phrase
   and no sponsorship topic word (`SPONSORSHIP_TOPIC`, src/checks.py:134), so
   `sponsorship_check` returns `not_stated` (not "Not checked", which would make Watcher B say
   cannot_tell). Watcher B maps not_stated to pass (src/watcher_b.py:61), Watcher A has no
   authorization rule, and the posting is proposed. runs/E_eval_split.txt.

7. **Changes made in prompts/03_fixes.md (2026-12-13), uncommitted:**
   - `prompts/03_fixes.md`: the prompt, verbatim (new).
   - `src/gate.py`: an empty proposal is REFUSED, reason EMPTY_PROPOSAL ("a yes to nothing is
     not a yes to something specific"), checked right after MALFORMED_BATCH, before the batch
     limit and the data age. Before: DEFERRED EMPTY_BATCH, checked after STALE_DATA.
   - `src/proposal.py`: `atomic_write` (temp file in the same folder + os.replace; refuses to
     replace an existing file); `write_batches` uses it, so it never overwrites a batch file.
     An empty proposal already produced one empty batch file; unchanged.
   - `scripts/stale_proposal_gate.py`: `--batch-dir` option (so a new run does not overwrite
     runs/proposals/20261207T004201Z/). New run: runs/A_stale_proposal_gate_03fixes.txt,
     gate REFUSED EMPTY_PROPOSAL (was DEFERRED STALE_DATA in runs/A_stale_proposal_gate.txt).
   - `scripts/controlled_failure.py` (new): the SEEDED trigger that isolates the URL check;
     dry run by default; `--live` sends at most 4 URL checks. Not run with `--live`.
   - `config/run.json`: `max_requests_per_board` 10 -> 15 (1 + 10 + 4). sha256 after:
     `fb2c04221386fac0de68f6c7ba4af6c3231d1bec49fb24925f3048a2d05163e3`. Recorded in
     `src/COPIED_FROM.md` under "2026-12-13: config/run.json changed".
   - `scripts/escalation_constructed.py` (new) -> runs/H_escalation_CONSTRUCTED.txt and
     runs/H_escalation_CONSTRUCTED/: ESCALATED SECURITY_CLEARANCE on a CONSTRUCTED posting.
   - `scripts/eval_split.py` (new) -> runs/E_eval_split.txt; `scripts/auth_wording_real.py` (new)
     -> runs/E_auth_wording_real.txt.
   - `tests/test_gate.py`: the empty-batch test now expects REFUSED EMPTY_PROPOSAL (fresh and
     stale); new test that an empty proposal still writes a batch file and never overwrites.
   - `tests/test_controlled_failure.py` (new): 8 offline tests with a fake transport.
   - `runs/C_tests_fixes.txt`, `runs/C_audit_fixes.txt`: test suite and auditor output.

## APPROVAL.md sections an amendment would need (from items 2 and 3)

- **Section 4 ("What the gate can say")**: REFUSED is listed for a fingerprint mismatch, wrong
  approver, scope mismatch or expired approval. The gate now also REFUSES an empty proposal
  (EMPTY_PROPOSAL), before the data age is checked. (Section 2, the predicate, has no condition
  "at least one posting".)
- **Section 1 ("The proposal")**: the controlled-failure trigger batch is not a section-1
  proposal. Its postings are not filtered by Watcher A or B, gone ids are bound to the Dec 6
  listing body (listing_sha256 of that body) while the scope's listing_fetched_at and fetch date
  are tonight's, and ids whose text would escalate are passed over.
- **Sections 2 and 4**, as already in the code since prompts/02_gate.md: a closed URL check gives
  REFUSED URL_CLOSED, and a missing check gives DEFERRED URL_NOT_CHECKED. Section 2 says a failed
  URL check stops the approval from counting, but section 4 does not name either outcome.
- **Section 3**, from the earlier batch_index fix (item 3 above): the hashed content now also
  includes batch_index and batch_count.
- Outside APPROVAL.md: CONTROLLED_FAILURE.md "How I will trigger it on purpose" says the proposal
  is built "from JS4's Dec 6 memory"; the trigger now binds it to tonight's listing fetch time.
