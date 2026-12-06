"""Tests for audit_submission.py.

Every test builds its own git repository under pytest's tmp_path (git init, local
user.name and user.email) with the submission folder as a subfolder, so `-- .` scoping is
exercised and nothing depends on this folder's real contents. Global and system git
config are switched off for the duration of each test.
"""

import os
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import audit_submission as aud  # noqa: E402

FOLDER_NAME = "js4-plan-evidence-memory"


@pytest.fixture(autouse=True)
def isolated_git(monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for var in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(var, raising=False)


class Repo:
    def __init__(self, tmp_path: Path):
        self.top = tmp_path / "repo"
        self.root = self.top / FOLDER_NAME
        self.root.mkdir(parents=True)
        self.git("init", "-q")
        self.git("config", "user.name", "Test Student")
        self.git("config", "user.email", "student@example.com")
        self.git("config", "commit.gpgsign", "false")

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-C", str(self.top), *args], check=True,
                              capture_output=True, text=True).stdout

    def write(self, rel: str, text: str, *, outside: bool = False) -> Path:
        p = (self.top if outside else self.root) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def commit(self, message: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD").strip()

    def auditor(self, stage: str = "build") -> aud.Auditor:
        return aud.Auditor(self.root, stage)

    def fill_required(self):
        for name in aud.REQUIRED_FILES:
            self.write(name, f"# {name}\n\ncontent\n")
        self.write("FRICTIONAL.md", "## 2026-12-06 Entry\nPrompt: prompts/01.md\n")


@pytest.fixture
def repo(tmp_path):
    return Repo(tmp_path)


def statuses(results):
    return [r.status for r in results]


def fails(results):
    return [r for r in results if r.status == aud.FAIL]


# --- 1. required_files ------------------------------------------------------------------------
def test_required_files_pass(repo):
    repo.fill_required()
    repo.write("prompts/.gitkeep", "")  # exempt even though empty
    repo.commit("add files")
    results = repo.auditor("submit").check_required_files()
    assert set(statuses(results)) == {aud.PASS}


def test_required_files_fail_on_empty_tracked_patch(repo):
    repo.fill_required()
    repo.write("review/02_diff.patch", "")
    repo.commit("add files")
    bad = fails(repo.auditor().check_required_files())
    assert [(r.path, r.reason) for r in bad] == [("review/02_diff.patch", "tracked file is empty or whitespace-only")]


def test_required_files_whitespace_only_is_empty(repo):
    repo.fill_required()
    repo.write("PLAN.md", "  \n\t\n")
    bad = fails(repo.auditor().check_required_files())
    assert [r.path for r in bad] == ["PLAN.md"]


def test_required_files_missing_is_skip_in_build_and_fail_in_submit(repo):
    repo.write("README.md", "x\n")
    repo.commit("readme")
    build = repo.auditor("build").check_required_files()
    submit = repo.auditor("submit").check_required_files()
    assert {r.path for r in build if r.status == aud.SKIP} == set(aud.REQUIRED_FILES) - {"README.md"}
    assert {r.path for r in fails(submit)} == set(aud.REQUIRED_FILES) - {"README.md"}
    assert not fails(build)


# --- 2. commit_named_paths --------------------------------------------------------------------
def test_commit_named_paths_pass(repo):
    repo.write("PLAN.md", "plan\n")
    repo.commit("Add PLAN.md and see https://example.com/notes.md (a URL, not a path)")
    repo.write("audit_allow.txt", "old/REMOVED.md | renamed to PLAN.md in the first commit\n")
    repo.commit("Allow old/REMOVED.md, which an earlier draft named")
    results = repo.auditor().check_commit_named_paths()
    assert not fails(results)
    assert any(r.path == "old/REMOVED.md" and "allowed" in r.reason for r in results)


def test_commit_named_paths_fail_on_missing_review_packet(repo):
    repo.write("review/01_test.txt", "output\n")
    repo.commit("Review: patch decided (review/REVIEW_PACKET.md); see review/01_test.txt.")
    bad = fails(repo.auditor().check_commit_named_paths())
    assert [r.path for r in bad] == ["review/REVIEW_PACKET.md"]
    assert "does not exist at HEAD" in bad[0].reason


def test_commit_named_paths_empty_reason_is_fail(repo):
    repo.write("audit_allow.txt", "review/REVIEW_PACKET.md |   \n")
    repo.commit("Name review/REVIEW_PACKET.md")
    bad = fails(repo.auditor().check_commit_named_paths())
    assert {r.path for r in bad} == {"audit_allow.txt:1", "review/REVIEW_PACKET.md"}


def test_commit_named_paths_ignores_commits_outside_folder(repo):
    repo.write("README.md", "x\n")
    repo.commit("inside")
    repo.write("other/file.txt", "y\n", outside=True)
    repo.commit("Outside the folder: names GONE.md")
    assert not fails(repo.auditor().check_commit_named_paths())


# --- 3. plan_frozen ---------------------------------------------------------------------------
PLAN = """# PLAN

## 1. Goal
Watch two boards.

## 2. Budgets
12 requests.

## 7. Change log
- v1
"""


def freeze(repo) -> str:
    repo.write("PLAN.md", PLAN)
    sha = repo.commit("Plan for review")
    repo.write("PLAN.md", PLAN.replace("# PLAN\n", f"# PLAN\n\nFrozen at the review commit {sha[:7]}\n"))
    return sha


def test_plan_frozen_pass_when_only_section_7_changes(repo):
    freeze(repo)
    text = (repo.root / "PLAN.md").read_text()
    repo.write("PLAN.md", text + "- v2 after review\n\n## 8. Appendix\nnew\n")
    results = repo.auditor().check_plan_frozen()
    assert len(fails(results)) == 1 and "8. Appendix" in fails(results)[0].reason  # new frozen-scope section
    repo.write("PLAN.md", text + "- v2 after review\n")
    assert statuses(repo.auditor().check_plan_frozen()) == [aud.PASS]


def test_plan_frozen_fail_when_frozen_section_edited(repo):
    sha = freeze(repo)
    text = (repo.root / "PLAN.md").read_text()
    repo.write("PLAN.md", text.replace("12 requests.", "20 requests."))
    bad = fails(repo.auditor().check_plan_frozen())
    assert len(bad) == 1
    assert '"## 2. Budgets" changed since ' + sha[:7] in bad[0].reason
    assert "-12 requests." in bad[0].detail and "+20 requests." in bad[0].detail


def test_plan_frozen_skip_without_hash(repo):
    repo.write("PLAN.md", "Frozen at the review commit (pending)\n\n## 1. Goal\nx\n")
    assert statuses(repo.auditor().check_plan_frozen()) == [aud.SKIP]


# --- 4. frictional_dated ----------------------------------------------------------------------
def test_frictional_dated_pass(repo):
    repo.write("README.md", "x\n")
    sha = repo.commit("first")
    repo.write("FRICTIONAL.md", f"## 2026-12-06 Recon\nCommit: {sha[:7]}.\n\n"
                                "## 2026-12-07 Auditor\nPrompt in prompts/01_audit_submission.md\n")
    assert statuses(repo.auditor().check_frictional_dated()) == [aud.PASS]


def test_frictional_dated_fail_without_date(repo):
    repo.write("README.md", "x\n")
    sha = repo.commit("first")
    repo.write("FRICTIONAL.md", f"## Recon capture\nCommit: {sha[:7]}.\n")
    bad = fails(repo.auditor().check_frictional_dated())
    assert len(bad) == 1 and '"## Recon capture"' in bad[0].reason and "YYYY-MM-DD" in bad[0].reason


def test_frictional_dated_fail_with_date_but_no_hash(repo):
    repo.write("README.md", "x\n")
    repo.commit("first")
    # "deadbeef" is hex-shaped but names no commit here, so it does not count.
    repo.write("FRICTIONAL.md", "## 2026-12-06 Recon\nI fixed it. deadbeef\n")
    bad = fails(repo.auditor().check_frictional_dated())
    assert len(bad) == 1 and '"## 2026-12-06 Recon"' in bad[0].reason and "no commit hash" in bad[0].reason


def test_frictional_dated_fail_on_impossible_date(repo):
    repo.write("FRICTIONAL.md", "## 2026-13-40 Typo\nprompts/01.md\n")
    assert len(fails(repo.auditor().check_frictional_dated())) == 1


# --- 5. zip_matches ---------------------------------------------------------------------------
def make_zip(repo, entries: dict[str, str]) -> Path:
    zpath = repo.root / "submission.zip"
    with zipfile.ZipFile(zpath, "w") as zf:
        for name, text in entries.items():
            zf.writestr(name, text)
    return zpath


def test_zip_matches_pass(repo):
    repo.write(".gitignore", "*.zip\n")
    repo.write("README.md", "x\n")
    repo.write("runs/a.txt", "y\n")
    repo.commit("files")
    z = make_zip(repo, {f"{FOLDER_NAME}/.gitignore": "*.zip\n", f"{FOLDER_NAME}/README.md": "x\n",
                        f"{FOLDER_NAME}/runs/": "", f"{FOLDER_NAME}/runs/a.txt": "y\n"})
    assert statuses(repo.auditor().check_zip_matches(str(z))) == [aud.PASS]


def test_zip_matches_fail_on_venv_and_missing_tracked_file(repo):
    repo.write(".gitignore", "*.zip\n")
    repo.write("README.md", "x\n")
    repo.write("PLAN.md", "p\n")
    repo.commit("files")
    z = make_zip(repo, {f"{FOLDER_NAME}/.gitignore": "*.zip\n", f"{FOLDER_NAME}/README.md": "x\n",
                        f"{FOLDER_NAME}/.venv/x": "binary"})
    bad = fails(repo.auditor().check_zip_matches(str(z)))
    assert any(r.path == f"{FOLDER_NAME}/.venv/x" and ".venv" in r.reason for r in bad)
    diff = [r for r in bad if "differs" in r.reason]
    assert len(diff) == 1
    assert "in zip, not tracked: .venv/x" in diff[0].detail
    assert "tracked, not in zip: PLAN.md" in diff[0].detail


def test_zip_matches_fail_on_dirty_tree_and_resume(repo):
    repo.write(".gitignore", "*.zip\n")
    repo.write("README.md", "x\n")
    repo.commit("files")
    repo.write("notes.txt", "untracked\n")
    z = make_zip(repo, {f"{FOLDER_NAME}/.gitignore": "", f"{FOLDER_NAME}/README.md": "",
                        f"{FOLDER_NAME}/My_Résumé.pdf": ""})
    reasons = [r.reason for r in fails(repo.auditor().check_zip_matches(str(z)))]
    assert any('"resume"' in r for r in reasons)
    assert any("working tree not clean" in r for r in reasons)


def test_zip_matches_skip_without_zip(repo):
    assert statuses(repo.auditor().check_zip_matches(None)) == [aud.SKIP]


# --- 6. citations -----------------------------------------------------------------------------
def test_citations_pass(repo):
    repo.write("runs/day2/trace.jsonl", '{"seq": 1}\n')
    repo.write("SIGNOFF.md", "Evidence: `runs/day2/trace.jsonl`.\n")
    repo.write("README.md", "See runs/day2/ for the run.\n")
    assert statuses(repo.auditor().check_citations()) == [aud.PASS]


def test_citations_fail_on_missing_run_file(repo):
    repo.write("SIGNOFF.md", "Evidence: runs/missing.txt.\n")
    bad = fails(repo.auditor().check_citations())
    assert [(r.path, r.reason) for r in bad] == [("SIGNOFF.md", "runs/missing.txt does not exist")]


def test_citations_fail_on_empty_run_file(repo):
    repo.write("runs/empty.txt", "\n")
    repo.write("EVIDENCE_MATRIX.md", "| claim | runs/empty.txt |\n")
    assert len(fails(repo.auditor().check_citations())) == 1


# --- whole run --------------------------------------------------------------------------------
def test_main_exit_codes(repo, capsys):
    repo.fill_required()
    repo.commit("all required files")
    assert aud.main(["--stage", "submit"], root=repo.root) == 0
    repo.write("SIGNOFF.md", "runs/missing.txt\n")
    assert aud.main(["--stage", "build"], root=repo.root) == 1
    out = capsys.readouterr().out
    assert "FAIL  citations  SIGNOFF.md  runs/missing.txt does not exist" in out
    assert out.rstrip().splitlines()[-1].startswith("summary:")
