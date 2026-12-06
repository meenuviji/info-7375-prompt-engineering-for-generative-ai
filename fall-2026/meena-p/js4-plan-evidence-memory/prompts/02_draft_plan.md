First, save this entire prompt, verbatim, to prompts/02_draft_plan.md. Then do the task.

Draft PLAN.md for Job-Search Agent 4 from DECISIONS.md (my decisions, authoritative) and recon/recon_report.md (facts about the existing JS2/JS3 code). Do not write any code. Do not run anything. Do not create or change any file other than PLAN.md. Where DECISIONS.md is silent or ambiguous, do not decide for me: write "OPEN: <question>" in that spot.

PLAN.md must contain exactly these sections, in this order:

Header lines: "Started from: <JS2/JS3 folders, with HEAD commit hashes from recon>", "Written: 2026-12-06, before any JS4 run", "Reviewer: Claude (claude.ai) as first reviewer; my verification of each criticism is in REVIEW.md; the review is saved verbatim in review/", and "Frozen at the review commit" with no hash yet.

## 1. Steps: a table with step, inputs, outputs, and permissions (read paths, write paths, network hosts from the allow-list). Cover: load day-1 memory from the saved JS2 responses; fetch day 2 per watcher; filter; run checks (liveness, new, location/remote, sponsorship text, pay); write memory with a version check; write notes; diff day 1 vs day 2; summary; recount check.

## 2. Dependency graph: the edges as a list, a statement of how acyclicity was checked, and a separate "Executable, not just acyclic" table. For each step, give what must exist or be true for it to start (a file present, the network allowed, budget left, the version expected) and what happens if it is not.

## 3. Evidence on the edges: a table with edge, what is handed over (file and fields), and a condition a stranger could test mechanically (counts match, required fields non-null, every quoted span found in the raw text at its offsets, the version equals the expected version). No condition may be a judgment like "looks good" or "is correct".

## 4. Stop conditions and refusal paths: a table with trigger, what the agent does, and what it reports, plus the failed-check rule from DECISIONS.md.

## 5. Budgets: a table with budget, limit, who can change it, and how.

## 6. Counterexample from review: leave the single line "Pending review."

## 7. Amendments (append-only): a table header only, with columns #, date, commit, finding that reopened the decision, old text (quoted), new text.

Keep it tight: tables over prose. When done, list every OPEN item.
