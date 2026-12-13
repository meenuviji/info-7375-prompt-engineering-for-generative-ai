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

FOLDER_NAME = "js5-gate-register-run"
REPO = "https://github.com/meenuviji/info-7375-prompt-engineering-for-generative-ai"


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
    repo.write("APPROVAL.md", "  \n\t\n")
    bad = fails(repo.auditor().check_required_files())
    assert [r.path for r in bad] == ["APPROVAL.md"]


def test_required_files_includes_all_ten_packet_documents():
    packet = [f for f in aud.REQUIRED_FILES if f.startswith("packet/")]
    assert len(packet) == 10 and packet[0] == "packet/01_brief.md" and packet[-1] == "packet/10_transfer_reflection.md"
    assert len(aud.REQUIRED_FILES) == 20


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
    repo.write("APPROVAL.md", "approval\n")
    repo.commit("Add APPROVAL.md and see https://example.com/notes.md (a URL, not a path)")
    repo.write("audit_allow.txt", "old/REMOVED.md | renamed to APPROVAL.md in the first commit\n")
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


# --- 3. approval_before_gate ------------------------------------------------------------------
def by_pair(results):
    return {r.path: r for r in results}


def test_approval_before_gate_pass(repo):
    repo.write("APPROVAL.md", "approved\n")
    repo.write("CONTROLLED_FAILURE.md", "planned failure\n")
    repo.commit("approval and controlled-failure plan")
    repo.write("src/gate.py", "GATE = True\n")
    repo.commit("gate")
    repo.write("runs/F_controlled_failure.txt", "failed as planned\n")
    repo.commit("controlled failure run")
    results = repo.auditor().check_approval_before_gate()
    assert statuses(results) == [aud.PASS, aud.PASS]


def test_approval_before_gate_fail_when_gate_first(repo):
    repo.write("src/gate.py", "GATE = True\n")
    gate = repo.commit("gate before approval")
    repo.write("APPROVAL.md", "approved afterwards\n")
    repo.commit("approval")
    pairs = by_pair(repo.auditor().check_approval_before_gate())
    r = pairs["APPROVAL.md < src/gate.py"]
    assert r.status == aud.FAIL and f"src/gate.py first added in {gate[:7]}, before APPROVAL.md" in r.reason
    assert pairs["CONTROLLED_FAILURE.md < runs/F_controlled_failure.txt"].status == aud.SKIP


def test_approval_before_gate_fail_when_same_commit(repo):
    repo.write("CONTROLLED_FAILURE.md", "plan\n")
    repo.write("runs/F_controlled_failure.txt", "run\n")
    repo.commit("both at once")
    r = by_pair(repo.auditor().check_approval_before_gate())["CONTROLLED_FAILURE.md < runs/F_controlled_failure.txt"]
    assert r.status == aud.FAIL and "same commit" in r.reason


def test_approval_before_gate_uses_first_add_not_later_edit(repo):
    repo.write("APPROVAL.md", "v1\n")
    repo.commit("approval")
    repo.write("src/gate.py", "x\n")
    repo.commit("gate")
    repo.write("APPROVAL.md", "v2 edited after the gate\n")
    repo.commit("edit approval")
    assert by_pair(repo.auditor().check_approval_before_gate())["APPROVAL.md < src/gate.py"].status == aud.PASS


def test_approval_before_gate_skip_when_missing(repo):
    assert statuses(repo.auditor().check_approval_before_gate()) == [aud.SKIP, aud.SKIP]  # no commits
    repo.write("APPROVAL.md", "approved\n")
    repo.commit("approval only")
    r = by_pair(repo.auditor().check_approval_before_gate())["APPROVAL.md < src/gate.py"]
    assert r.status == aud.SKIP and "src/gate.py has not been committed yet" in r.reason


def test_approval_before_gate_fail_when_gate_committed_without_approval(repo):
    repo.write("src/gate.py", "x\n")
    repo.write("APPROVAL.md", "written but not committed\n")
    repo.git("add", f"{FOLDER_NAME}/src/gate.py")
    repo.git("commit", "-q", "-m", "gate only")
    gate = repo.git("rev-parse", "HEAD").strip()
    r = by_pair(repo.auditor().check_approval_before_gate())["APPROVAL.md < src/gate.py"]
    assert r.status == aud.FAIL
    assert r.reason == (f"src/gate.py was first added in {gate[:7]}, but APPROVAL.md has not been committed; "
                        "committing APPROVAL.md now cannot make it older")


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
    repo.write("APPROVAL.md", "p\n")
    repo.commit("files")
    z = make_zip(repo, {f"{FOLDER_NAME}/.gitignore": "*.zip\n", f"{FOLDER_NAME}/README.md": "x\n",
                        f"{FOLDER_NAME}/.venv/x": "binary"})
    bad = fails(repo.auditor().check_zip_matches(str(z)))
    assert any(r.path == f"{FOLDER_NAME}/.venv/x" and ".venv" in r.reason for r in bad)
    diff = [r for r in bad if "differs" in r.reason]
    assert len(diff) == 1
    assert "in zip, not tracked: .venv/x" in diff[0].detail
    assert "tracked, not in zip: APPROVAL.md" in diff[0].detail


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


def test_zip_matches_fail_when_zip_outside_folder(repo):
    outside = repo.write("elsewhere.zip", "", outside=True)
    bad = fails(repo.auditor().check_zip_matches(str(outside)))
    assert len(bad) == 1 and "outside this folder" in bad[0].reason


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
    repo.write("CLAIMS.md", "| claim | runs/empty.txt |\n")
    assert len(fails(repo.auditor().check_citations())) == 1


def test_citations_checks_packet_and_new_docs(repo):
    repo.write("runs/F_controlled_failure.txt", "failed as planned\n")
    repo.write("packet/07_evidence.md", "See runs/F_controlled_failure.txt.\n")
    repo.write("DECISION.md", "Based on runs/F_controlled_failure.txt\n")
    assert statuses(repo.auditor().check_citations()) == [aud.PASS]
    repo.write("packet/09_audit_note.md", "Also runs/gone.txt\n")
    repo.write("AUDIT_NOTE.md", "runs/also_gone.txt\n")
    bad = fails(repo.auditor().check_citations())
    assert {(r.path, r.reason) for r in bad} == {("packet/09_audit_note.md", "runs/gone.txt does not exist"),
                                                 ("AUDIT_NOTE.md", "runs/also_gone.txt does not exist")}


# --- 7. links --------------------------------------------------------------------------------
def committed_file(repo) -> tuple[str, str]:
    """Commit runs/a.txt; return (sha, its path from the repository top)."""
    repo.write("runs/a.txt", "run output\n")
    return repo.commit("run"), f"{FOLDER_NAME}/runs/a.txt"


def test_links_relative_pass(repo):
    repo.write("runs/a.txt", "x\n")
    repo.write("README.md", "[run](runs/a.txt) [brief](packet/01_brief.md#goal) [top](#top) "
                            "`[in code](nope.md)` [web](https://example.com/x.md)\n")
    repo.write("packet/01_brief.md", "[back](../README.md) and [run](<../runs/a.txt> \"title\")\n")
    results = repo.auditor().check_links()
    assert statuses(results) == [aud.PASS] and "6 link(s) in 2 file(s)" in results[0].reason


def test_links_relative_fail_missing_and_outside(repo):
    repo.write("README.md", "intro\n\n[gone](runs/missing.txt)\n")
    repo.write("other.md", "x\n", outside=True)
    repo.write("packet/04_plan.md", "[out](../../other.md) [dir](../packet)\n")
    bad = fails(repo.auditor().check_links())
    assert [(r.path, r.reason) for r in bad] == [
        ("README.md:3", "[gone](runs/missing.txt): runs/missing.txt does not exist"),
        ("packet/04_plan.md:1", "[out](../../other.md): resolves outside the folder"),
        ("packet/04_plan.md:1", "[dir](../packet): packet is not a file"),
    ]


def test_links_pinned_pass(repo):
    sha, path = committed_file(repo)
    repo.write("SOURCES.md", f"[pinned]({REPO}/blob/{sha}/{path}#L1)\n[commit]: {REPO}/commit/{sha}\n")
    assert statuses(repo.auditor().check_links()) == [aud.PASS]


def test_links_fail_on_blob_main_and_unpinned(repo):
    sha, path = committed_file(repo)
    repo.write("SOURCES.md", f"[main]({REPO}/blob/main/{path})\n"
                             f"[short]({REPO}/blob/{sha[:7]}/{path})\n"
                             f"<{REPO}>\n")
    bad = fails(repo.auditor().check_links())
    assert [r.path for r in bad] == ["SOURCES.md:1", "SOURCES.md:2", "SOURCES.md:3"]
    assert bad[0].reason == f"[main]({REPO}/blob/main/{path}): blob/main is not pinned to a 40-hex commit " \
                            "(never a branch such as main)"
    assert "not pinned to a 40-hex commit" in bad[1].reason
    assert "is not pinned (use blob/<40-hex commit>/<path>)" in bad[2].reason


def test_links_fail_when_git_show_fails(repo):
    sha, path = committed_file(repo)
    absent = "0" * 40
    repo.write("SOURCES.md", f"[wrong path]({REPO}/blob/{sha}/{FOLDER_NAME}/runs/b.txt)\n"
                             f"[no commit]({REPO}/blob/{absent}/{path})\n")
    bad = fails(repo.auditor().check_links())
    assert [r.path for r in bad] == ["SOURCES.md:1", "SOURCES.md:2"]
    assert f"git show {sha}:{FOLDER_NAME}/runs/b.txt failed" in bad[0].reason
    assert f"commit {absent} is not in this repository" in bad[1].reason


def test_links_skip_without_markdown(repo):
    assert statuses(repo.auditor().check_links()) == [aud.SKIP]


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
