First, save this entire prompt, verbatim, to prompts/05_apply_followups.md. Then do the task.

REVIEW.md now has a section "Follow-up decisions after applying the review". Apply decisions 2 to 6 to PLAN.md exactly as written there:
- §4: the INJECTION_FLAGGED code.
- §1, §3 and §4: the url_status states, the derived status order, and replacing every not_verified_live with url_status not_checked plus its reason code; also the rule that a failed listing request stops the run with no v2.
- §1 step 4 and §3: Watcher B's precedence.
- §1 step 8: the diff description.
- §6: under the Known conflicts list, add one line: "Resolved by review: C1 by R14, C2 by R1, C3 by R6, C4 by R8, C5 by R6, G1 by R10, G2 by R9, G3 by R5; C6 stands (O5 chose datadog over D1's board #1)."

Then, in §6, replace the line "Pending review." (or the empty spot directly under the "## 6." heading, if that line is gone) with the paragraph under "## Counterexample chosen" in REVIEW.md, copied verbatim, followed by the line "Verified by me; see REVIEW.md row R1."

Do not change §7, DECISIONS.md, REVIEW.md, or any other file. Do not write code. Do not run any git commands. When done, run these and show the output: grep -n "OPEN:" PLAN.md ; grep -c "not_verified_live" PLAN.md ; grep -n "^## " PLAN.md
