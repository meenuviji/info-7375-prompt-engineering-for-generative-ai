First, save this entire prompt, verbatim, to prompts/01_audit_submission.md. Then do the task.

Build a submission auditor for this folder. It checks the submission's files and git history, not the agent. Python 3.12, standard library only, plus pytest for tests. Offline only. Create audit_submission.py, tests/test_audit_submission.py, and requirements.txt (pytest only for now). If .venv does not exist, create it with python3.12 -m venv .venv and install requirements.txt.

Usage: python audit_submission.py --stage build|submit [--zip PATH]. Each check prints PASS, FAIL, or SKIP with a one-line reason and the file involved. Exit 0 only if there is no FAIL. In build stage, a required file that does not exist yet is SKIP; in submit stage it is FAIL. Run git through subprocess, scoped to this folder (git -C <folder> ... -- .). Never read or modify anything outside this folder.

Checks:
1. required_files: README.md, PLAN.md, REVIEW.md, PREMORTEM.md, EVIDENCE_MATRIX.md, SIGNOFF.md, SOURCES.md, FRICTIONAL.md each exist and are not empty or whitespace-only. Every tracked file in the folder is non-empty, except .gitkeep.
2. commit_named_paths: for each commit touching this folder (git log --format=%H%n%B -- .), find tokens that look like relative file paths (they end in .md .py .json .jsonl .csv .txt .patch .toml .yml or .yaml, and have no URL scheme). Resolve each relative to the folder. FAIL if one does not exist at HEAD, unless it is listed in audit_allow.txt as "<path> | <reason>". A line with an empty reason is itself a FAIL.
3. plan_frozen: PLAN.md contains a line "Frozen at the review commit <7-40 hex chars>". If the line is absent or has no hash, SKIP. Otherwise, compare every "## " section of PLAN.md whose heading does not start with "## 7." between that commit and the working tree. FAIL on any difference, and print a unified diff of the differing section.
4. frictional_dated: every "## " heading in FRICTIONAL.md starts with YYYY-MM-DD. Every entry contains a 7-to-40-character hex commit hash or a path starting with prompts/. FAIL names the entry.
5. zip_matches (only with --zip): the zip's paths, with the leading "js4-plan-evidence-memory/" stripped, equal git ls-files for this folder. Print each difference. FAIL on any entry under .venv/, __pycache__/, .pytest_cache/, .env, .DS_Store, or with "resume" in its name (case-insensitive). FAIL if git status --porcelain -- . is non-empty.
6. citations: every path starting with runs/ that appears in SIGNOFF.md, EVIDENCE_MATRIX.md, or README.md exists and is non-empty.

Tests: for each check, one PASS case and one FAIL case, each in a temporary git repo created inside the test (git init, local user.name and user.email). Required FAIL cases: an empty .patch file; a commit message naming REVIEW_PACKET.md, which does not exist; a frozen PLAN section edited after the recorded commit; a FRICTIONAL entry with no date; one with a date but no hash; a zip containing .venv/x and missing a tracked file; SIGNOFF.md citing runs/missing.txt. The tests must not depend on this folder's real contents.

Finally, run .venv/bin/python -m pytest -q tests/test_audit_submission.py and .venv/bin/python audit_submission.py --stage build, and show both outputs in full. Do not commit.
