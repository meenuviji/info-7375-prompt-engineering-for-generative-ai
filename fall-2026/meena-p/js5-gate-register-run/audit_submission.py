#!/usr/bin/env python3
"""Submission auditor for js5-gate-register-run.

Adapted from ../js4-plan-evidence-memory/audit_submission.py at commit 7364691.

Checks the submission's files and git history, not the agent. Python 3.12, standard
library only, offline. Git runs as `git -C <folder> ...`; history queries are scoped to the
folder with `-- .` or a path inside it. The links check also runs `git show <commit>:<path>`
for pinned GitHub links, which reads repository objects (read-only). Every working-tree file
read is resolved (following symlinks) and refused if it lands outside the folder. The
auditor never writes anything.

Usage: python audit_submission.py --stage build|submit [--zip PATH]

Each result line is: STATUS  check  path  reason. Exit 0 only if no line is FAIL.
In build stage a required file that does not exist yet is SKIP; in submit stage it is FAIL.

Checks: required_files, commit_named_paths, approval_before_gate, frictional_dated,
zip_matches, citations, links (the brief is saved in prompts/01_auditor.md).
"""

from __future__ import annotations

import argparse
import datetime
import posixpath
import re
import subprocess
import sys
import unicodedata
import urllib.parse
import zipfile
from dataclasses import dataclass
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
ZIP_PREFIX = "js5-gate-register-run/"

PACKET_FILES = ("packet/01_brief.md", "packet/02_data_boundary.md", "packet/03_action_surface_map.md",
                "packet/04_plan.md", "packet/05_gates.md", "packet/06_premortem.md",
                "packet/07_evidence.md", "packet/08_artifact.md", "packet/09_audit_note.md",
                "packet/10_transfer_reflection.md")
REQUIRED_FILES = ("README.md", "APPROVAL.md", "REGISTER.md", "CONTROLLED_FAILURE.md", "CLAIMS.md",
                  "AUDIT_NOTE.md", "DECISION.md", "SIGNOFF.md", "SOURCES.md", "FRICTIONAL.md",
                  *PACKET_FILES)
EMPTY_EXEMPT = ".gitkeep"
ALLOW_FILE = "audit_allow.txt"
CITING_FILES = ("SIGNOFF.md", "CLAIMS.md", "README.md", "AUDIT_NOTE.md", "DECISION.md")  # + packet/*.md
# (must be committed first, must be committed later): the earlier file's first commit has to
# be a proper ancestor of the later file's first commit.
ORDERED_PAIRS = (("APPROVAL.md", "src/gate.py"),
                 ("CONTROLLED_FAILURE.md", "runs/F_controlled_failure.txt"))
REPO_URL = "github.com/meenuviji/info-7375-prompt-engineering-for-generative-ai"
FORBIDDEN_DIRS = (".venv", "__pycache__", ".pytest_cache")
FORBIDDEN_NAMES = (".env", ".DS_Store")

PASS, FAIL, SKIP = "PASS", "FAIL", "SKIP"

# A path-like token: path characters only, ending in one of the listed extensions.
# A token with ":" (a URL scheme such as https:) can never match.
PATH_TOKEN = re.compile(r"[A-Za-z0-9_.\-/]+\.(?:md|py|jsonl|json|csv|txt|patch|toml|yml|yaml)")
TOKEN_SPLIT = re.compile(r"[\s`'\"()\[\]{}<>,;|]+")
TRAILING_PUNCT = ".,:;!?"
DATED_HEADING = re.compile(r"^## (\d{4}-\d{2}-\d{2})(?!\d)")
HEX_TOKEN = re.compile(r"(?<![0-9A-Za-z])[0-9a-fA-F]{7,40}(?![0-9A-Za-z])")
PROMPTS_PATH = re.compile(r"(?<![\w./-])prompts/[\w./-]*[\w-]")
RUNS_PATH = re.compile(r"(?<![\w./-])runs/[^\s`'\"()\[\]{}<>,;|]+")

# Markdown links. Inline: [text](target "optional title"), images included; the target may be
# <bracketed> or contain one level of balanced parentheses. Reference definitions:
# [label]: target. Autolinks: <https://...>. Code spans and fenced code blocks are ignored.
INLINE_LINK = re.compile(r"\[[^\]\n]*\]\(\s*(<[^>\n]*>|[^\s()<>]*(?:\([^\s()]*\)[^\s()<>]*)*)"
                         r"(?:\s+(?:\"[^\"\n]*\"|'[^'\n]*'))?\s*\)")
REF_DEF = re.compile(r"^ {0,3}\[[^\]\n]+\]:\s*(<[^>\n]*>|\S+)")
AUTOLINK = re.compile(r"<([A-Za-z][A-Za-z0-9+.-]*:[^\s<>]*)>")
CODE_SPAN = re.compile(r"(`+)(?:(?!\1).)+?\1")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
REPO_LINK = re.compile(r"^https?://(?:www\.)?" + re.escape(REPO_URL) + r"(?=[/?#]|$)(.*)$", re.I)
FULL_SHA = re.compile(r"[0-9a-fA-F]{40}")


@dataclass(frozen=True)
class Result:
    check: str
    status: str
    path: str
    reason: str
    detail: str = ""  # extra lines printed after the result (diffs, difference lists)

    def line(self) -> str:
        return f"{self.status}  {self.check}  {self.path}  {self.reason}"


def is_blank(path: Path) -> bool:
    """Zero bytes or whitespace only."""
    return not path.read_bytes().strip()


def split_sections(text: str) -> list[tuple[str, list[str]]]:
    """'## ' sections: (heading line, body lines without line endings). Text before the
    first '## ' heading belongs to no section. Trailing blank lines are dropped so that
    adding a section after this one does not count as changing it."""
    sections: list[tuple[str, list[str]]] = []
    for line in text.splitlines():
        if line.startswith("## "):
            sections.append((line, [line]))
        elif sections:
            sections[-1][1].append(line)
    out = []
    for heading, lines in sections:
        while len(lines) > 1 and not lines[-1].strip():
            lines.pop()
        out.append((heading, lines))
    return out


def link_targets(text: str) -> list[tuple[int, str, str]]:
    """(line number, link as written, target) for every markdown link outside code."""
    found = []
    fence = None
    for lineno, line in enumerate(text.splitlines(), 1):
        m = FENCE.match(line)
        if fence is None and m:
            fence = m.group(1)
            continue
        if fence is not None:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
            continue
        line = CODE_SPAN.sub(lambda c: " " * len(c.group(0)), line)
        for m in INLINE_LINK.finditer(line):
            found.append((lineno, m.group(0), m.group(1)))
        if (m := REF_DEF.match(line)):
            found.append((lineno, m.group(0).strip(), m.group(1)))
        for m in AUTOLINK.finditer(line):
            found.append((lineno, m.group(0), m.group(1)))
    return [(n, written, t[1:-1] if t.startswith("<") and t.endswith(">") else t)
            for n, written, t in found]


def plain(name: str) -> str:
    """Lowercase, accents removed: 'Résumé' -> 'resume'."""
    decomposed = unicodedata.normalize("NFKD", name)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).lower()


class Auditor:
    def __init__(self, root: Path, stage: str):
        if stage not in ("build", "submit"):
            raise ValueError(f"stage must be build or submit, not {stage!r}")
        self.root = Path(root).resolve()
        self.stage = stage

    # --- helpers ---------------------------------------------------------------------------
    def git(self, *args: str) -> tuple[int, str, str]:
        proc = subprocess.run(["git", "-c", "core.quotepath=false", "-C", str(self.root), *args],
                              capture_output=True)
        return (proc.returncode, proc.stdout.decode("utf-8", "replace"),
                proc.stderr.decode("utf-8", "replace").strip())

    def inside(self, rel: str) -> Path | None:
        """The real path of rel under the folder, or None if it resolves outside it."""
        p = (self.root / rel).resolve()
        return p if p == self.root or p.is_relative_to(self.root) else None

    def read_text(self, rel: str) -> str | None:
        p = self.inside(rel)
        if p is None or not p.is_file():
            return None
        return p.read_text(encoding="utf-8", errors="replace")

    def missing_status(self) -> str:
        return SKIP if self.stage == "build" else FAIL

    def has_head(self) -> bool:
        return self.git("rev-parse", "--verify", "-q", "HEAD")[0] == 0

    def is_commit(self, rev: str) -> bool:
        return self.git("rev-parse", "--verify", "-q", f"{rev}^{{commit}}")[0] == 0

    def tracked_files(self) -> list[str]:
        code, out, err = self.git("ls-files", "-z", "--", ".")
        if code != 0:
            raise RuntimeError(f"git ls-files failed: {err}")
        return [p for p in out.split("\0") if p]

    def head_files(self) -> set[str]:
        code, out, err = self.git("ls-tree", "-r", "--name-only", "-z", "HEAD", "--", ".")
        if code != 0:
            raise RuntimeError(f"git ls-tree failed: {err}")
        return {p for p in out.split("\0") if p}

    # --- 1. required_files -----------------------------------------------------------------
    def check_required_files(self) -> list[Result]:
        c = "required_files"
        out = []
        for name in REQUIRED_FILES:
            p = self.inside(name)
            if p is None:
                out.append(Result(c, FAIL, name, "resolves outside the folder"))
            elif not p.exists():
                out.append(Result(c, self.missing_status(), name, f"does not exist yet ({self.stage} stage)"))
            elif not p.is_file():
                out.append(Result(c, FAIL, name, "is not a regular file"))
            elif is_blank(p):
                out.append(Result(c, FAIL, name, "is empty or whitespace-only"))
            else:
                out.append(Result(c, PASS, name, "exists and is not empty"))
        tracked = self.tracked_files()
        bad = []
        for rel in tracked:
            if posixpath.basename(rel) == EMPTY_EXEMPT:
                continue
            p = self.inside(rel)
            if p is None:
                bad.append(Result(c, FAIL, rel, "tracked file resolves outside the folder"))
            elif not p.exists():
                bad.append(Result(c, FAIL, rel, "tracked but missing from the working tree"))
            elif p.is_file() and is_blank(p):
                bad.append(Result(c, FAIL, rel, "tracked file is empty or whitespace-only"))
        out.extend(bad or [Result(c, PASS, ".", f"all {len(tracked)} tracked files are non-empty "
                                                 f"({EMPTY_EXEMPT} exempt)")])
        return out

    # --- 2. commit_named_paths -------------------------------------------------------------
    def load_allow(self) -> tuple[dict[str, str], list[Result]]:
        c = "commit_named_paths"
        text = self.read_text(ALLOW_FILE)
        allowed: dict[str, str] = {}
        problems: list[Result] = []
        if text is None:
            return allowed, problems
        for lineno, line in enumerate(text.splitlines(), 1):
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            where = f"{ALLOW_FILE}:{lineno}"
            if "|" not in s:
                problems.append(Result(c, FAIL, where, 'line is not "<path> | <reason>"'))
                continue
            path, reason = (part.strip() for part in s.split("|", 1))
            if not path:
                problems.append(Result(c, FAIL, where, "empty path"))
            elif not reason:
                problems.append(Result(c, FAIL, where, f"empty reason for {path}"))
            else:
                allowed[posixpath.normpath(path)] = reason
        return allowed, problems

    @staticmethod
    def path_tokens(message: str) -> set[str]:
        found = set()
        for raw in TOKEN_SPLIT.split(message):
            tok = raw.rstrip(TRAILING_PUNCT)
            if not tok or tok.startswith(("/", "~")) or not PATH_TOKEN.fullmatch(tok):
                continue
            stem = posixpath.basename(tok).rsplit(".", 1)[0]
            if re.search(r"[A-Za-z0-9_]", stem):  # not just dots, e.g. "..md"
                found.add(tok)
        return found

    def check_commit_named_paths(self) -> list[Result]:
        c = "commit_named_paths"
        if not self.has_head():
            return [Result(c, self.missing_status(), ".", "no commits yet")]
        allowed, out = self.load_allow()
        code, log, err = self.git("log", "--format=%x00%H%n%B", "--", ".")
        if code != 0:
            return out + [Result(c, FAIL, ".", f"git log failed: {err}")]
        head = self.head_files()
        named: dict[str, list[str]] = {}
        commits = [chunk for chunk in log.split("\0") if chunk.strip()]
        for chunk in commits:
            sha, _, body = chunk.partition("\n")
            for tok in self.path_tokens(body):
                named.setdefault(posixpath.normpath(tok), []).append(sha[:7])
        failed = False
        for rel in sorted(named):
            shas = ", ".join(dict.fromkeys(named[rel]))
            if rel in allowed:
                out.append(Result(c, PASS, rel, f"missing at HEAD but allowed ({ALLOW_FILE}): {allowed[rel]}"))
            elif rel == ".." or rel.startswith("../"):
                failed = True
                out.append(Result(c, FAIL, rel, f"named in commit {shas}; resolves outside the folder"))
            elif rel not in head:
                failed = True
                out.append(Result(c, FAIL, rel, f"named in commit {shas}; does not exist at HEAD"))
        if not failed and not any(r.status == FAIL for r in out):
            out.append(Result(c, PASS, ".", f"{len(named)} path(s) named in {len(commits)} commit(s) "
                                            f"exist at HEAD or are allow-listed"))
        return out

    # --- 3. approval_before_gate ----------------------------------------------------------
    def first_added(self, rel: str) -> str | None:
        """The oldest commit (in HEAD's history) that added rel, or None."""
        if not self.has_head():
            return None
        code, out, err = self.git("log", "--diff-filter=A", "--format=%H", "--", rel)
        if code != 0:
            raise RuntimeError(f"git log failed for {rel}: {err}")
        shas = out.split()
        return shas[-1] if shas else None

    def is_ancestor(self, older: str, newer: str) -> bool:
        return self.git("merge-base", "--is-ancestor", older, newer)[0] == 0

    def check_approval_before_gate(self) -> list[Result]:
        c = "approval_before_gate"
        out = []
        for earlier, later in ORDERED_PAIRS:
            where = f"{earlier} < {later}"
            a, b = self.first_added(earlier), self.first_added(later)
            if b is None and a is None:
                out.append(Result(c, SKIP, where, "neither file has been committed yet"))
            elif b is None:
                out.append(Result(c, SKIP, where, f"{later} has not been committed yet "
                                                  f"({earlier} first added in {a[:7]})"))
            elif a is None:
                out.append(Result(c, FAIL, where, f"{later} was first added in {b[:7]}, but {earlier} has "
                                                  f"not been committed; committing {earlier} now cannot "
                                                  "make it older"))
            elif a == b:
                out.append(Result(c, FAIL, where, f"both first added in the same commit {a[:7]}; "
                                                  f"{earlier} must be committed earlier"))
            elif self.is_ancestor(a, b):
                out.append(Result(c, PASS, where, f"{earlier} first added in {a[:7]}, older than "
                                                  f"{later} first added in {b[:7]}"))
            elif self.is_ancestor(b, a):
                out.append(Result(c, FAIL, where, f"{later} first added in {b[:7]}, before {earlier} "
                                                  f"first added in {a[:7]}"))
            else:
                out.append(Result(c, FAIL, where, f"first commits {a[:7]} ({earlier}) and {b[:7]} ({later}) "
                                                  "are on different lines of history"))
        return out

    # --- 4. frictional_dated ---------------------------------------------------------------
    def check_frictional_dated(self) -> list[Result]:
        c = "frictional_dated"
        text = self.read_text("FRICTIONAL.md")
        if text is None:
            return [Result(c, self.missing_status(), "FRICTIONAL.md", "FRICTIONAL.md does not exist")]
        entries = split_sections(text)
        if not entries:
            return [Result(c, FAIL, "FRICTIONAL.md", 'no "## " entries')]
        out = []
        for heading, lines in entries:
            m = DATED_HEADING.match(heading)
            date_ok = False
            if m:
                try:
                    datetime.date.fromisoformat(m.group(1))
                    date_ok = True
                except ValueError:
                    pass
            if not date_ok:
                out.append(Result(c, FAIL, "FRICTIONAL.md", f'entry "{heading}" does not start with a YYYY-MM-DD date'))
            body = "\n".join(lines)
            has_commit = any(self.is_commit(tok) for tok in dict.fromkeys(HEX_TOKEN.findall(body)))
            if not has_commit and not PROMPTS_PATH.search(body):
                out.append(Result(c, FAIL, "FRICTIONAL.md",
                                  f'entry "{heading}" names no commit hash of this repository and no prompts/ path'))
        return out or [Result(c, PASS, "FRICTIONAL.md", f"{len(entries)} entr{'y' if len(entries) == 1 else 'ies'} "
                                                        "dated, each citing a commit or a prompts/ path")]

    # --- 5. zip_matches --------------------------------------------------------------------
    @staticmethod
    def forbidden(name: str) -> str | None:
        parts = [p for p in name.split("/") if p]
        for part in parts:
            if part in FORBIDDEN_DIRS:
                return f"entry under {part}/"
            if part in FORBIDDEN_NAMES:
                return f"{part} entry"
        if "resume" in plain(name):
            return 'name contains "resume"'
        return None

    def check_zip_matches(self, zip_arg: str | None) -> list[Result]:
        c = "zip_matches"
        if zip_arg is None:
            return [Result(c, SKIP, "-", "no --zip given")]
        zpath = Path(zip_arg)
        zpath = (zpath if zpath.is_absolute() else Path.cwd() / zpath).resolve()
        if not (zpath == self.root or zpath.is_relative_to(self.root)):
            return [Result(c, FAIL, zip_arg, "zip is outside this folder; the auditor reads nothing outside it")]
        if not zpath.is_file():
            return [Result(c, FAIL, zip_arg, "zip file does not exist")]
        try:
            with zipfile.ZipFile(zpath) as zf:
                names = zf.namelist()
        except zipfile.BadZipFile as e:
            return [Result(c, FAIL, zip_arg, f"not a readable zip: {e}")]
        out = []
        in_zip = set()
        for name in names:
            rel = name.removeprefix(ZIP_PREFIX)
            reason = self.forbidden(name)
            if reason:
                out.append(Result(c, FAIL, name, reason))
            if name.startswith("/") or ".." in name.split("/"):
                out.append(Result(c, FAIL, name, "unsafe path in zip (absolute or '..')"))
            if rel and not rel.endswith("/"):
                in_zip.add(rel)
        tracked = set(self.tracked_files())
        extra, missing = sorted(in_zip - tracked), sorted(tracked - in_zip)
        if extra or missing:
            detail = "\n".join([f"  in zip, not tracked: {p}" for p in extra] +
                               [f"  tracked, not in zip: {p}" for p in missing])
            out.append(Result(c, FAIL, zip_arg, f"zip differs from git ls-files: {len(extra)} extra, "
                                                f"{len(missing)} missing", detail))
        code, status, err = self.git("status", "--porcelain", "--", ".")
        if code != 0:
            out.append(Result(c, FAIL, ".", f"git status failed: {err}"))
        elif status.strip():
            lines = status.rstrip("\n").splitlines()
            out.append(Result(c, FAIL, ".", f"working tree not clean: {len(lines)} line(s) in git status --porcelain",
                              "\n".join(f"  {ln}" for ln in lines)))
        return out or [Result(c, PASS, zip_arg, f"{len(in_zip)} file(s) match git ls-files; working tree clean")]

    # --- 6. citations ----------------------------------------------------------------------
    def check_citations(self) -> list[Result]:
        c = "citations"
        out = []
        present = 0
        count = 0
        docs = list(CITING_FILES) + self.packet_docs()
        for doc in docs:
            text = self.read_text(doc)
            if text is None:
                continue
            present += 1
            for raw in dict.fromkeys(RUNS_PATH.findall(text)):
                cited = raw.rstrip(TRAILING_PUNCT)
                count += 1
                p = self.inside(cited)
                if p is None:
                    out.append(Result(c, FAIL, doc, f"{cited} resolves outside the folder"))
                elif not p.exists():
                    out.append(Result(c, FAIL, doc, f"{cited} does not exist"))
                elif p.is_file() and is_blank(p):
                    out.append(Result(c, FAIL, doc, f"{cited} is empty or whitespace-only"))
                elif p.is_dir() and not any(f.is_file() and not is_blank(f) for f in p.rglob("*")):
                    out.append(Result(c, FAIL, doc, f"{cited} is a directory with no non-empty file"))
        if not present:
            return [Result(c, SKIP, ", ".join(CITING_FILES) + ", packet/*.md", "none of these files exists yet")]
        return out or [Result(c, PASS, ", ".join(d for d in docs if self.read_text(d) is not None),
                              f"{count} runs/ citation(s), all exist and are non-empty")]

    # --- 7. links --------------------------------------------------------------------------
    def packet_docs(self) -> list[str]:
        return self.md_docs("packet")

    def md_docs(self, sub: str = "") -> list[str]:
        """*.md files directly in the folder (sub="") or in sub/, as folder-relative paths."""
        base = self.inside(sub) if sub else self.root
        if base is None or not base.is_dir():
            return []
        return sorted(posixpath.join(sub, p.name) if sub else p.name
                      for p in base.glob("*.md") if self.inside(posixpath.join(sub, p.name)) is not None
                      and p.is_file())

    def link_problem(self, doc: str, target: str) -> str | None:
        """Why this link target fails, or None if it passes or is not checked."""
        m = REPO_LINK.match(target)
        if m:
            return self.repo_link_problem(m.group(1))
        if SCHEME.match(target) or target.startswith("//"):
            return None  # another site: not checked (offline)
        path = urllib.parse.unquote(re.split(r"[?#]", target, maxsplit=1)[0])
        if not path:
            return None  # same-page anchor
        if path.startswith("/"):
            return "absolute path; link relative to the file instead"
        rel = posixpath.normpath(posixpath.join(posixpath.dirname(doc), path))
        p = self.inside(rel)
        if rel == ".." or rel.startswith("../") or p is None:
            return "resolves outside the folder"
        if not p.exists():
            return f"{rel} does not exist"
        if not p.is_file():
            return f"{rel} is not a file"
        return None

    def repo_link_problem(self, rest: str) -> str | None:
        parts = [x for x in re.split(r"[?#]", rest, maxsplit=1)[0].split("/") if x]
        if len(parts) < 2 or parts[0] not in ("blob", "tree", "raw", "commit"):
            return "link to the course repository is not pinned (use blob/<40-hex commit>/<path>)"
        kind, ref = parts[0], parts[1]
        if not FULL_SHA.fullmatch(ref):
            return f"{kind}/{ref} is not pinned to a 40-hex commit (never a branch such as main)"
        ref = ref.lower()
        if not self.is_commit(ref):
            return f"commit {ref} is not in this repository"
        if kind == "commit":
            return None
        path = urllib.parse.unquote("/".join(parts[2:]))
        if not path:
            return f"no path after {kind}/{ref}"
        code, _, err = self.git("show", f"{ref}:{path}")
        if code != 0:
            return f"git show {ref}:{path} failed: {err.splitlines()[0] if err else 'exit ' + str(code)}"
        return None

    def check_links(self) -> list[Result]:
        c = "links"
        docs = self.md_docs() + self.packet_docs()
        if not docs:
            return [Result(c, SKIP, "*.md, packet/*.md", "no markdown files yet")]
        out = []
        count = 0
        for doc in docs:
            text = self.read_text(doc)
            if text is None:
                continue
            for lineno, written, target in link_targets(text):
                count += 1
                problem = self.link_problem(doc, target)
                if problem:
                    out.append(Result(c, FAIL, f"{doc}:{lineno}", f"{written}: {problem}"))
        return out or [Result(c, PASS, "*.md, packet/*.md", f"{count} link(s) in {len(docs)} file(s): "
                                                           "relative links resolve, repository links pinned")]

    # --- run -------------------------------------------------------------------------------
    def run(self, zip_arg: str | None = None) -> list[Result]:
        checks = [("required_files", self.check_required_files),
                  ("commit_named_paths", self.check_commit_named_paths),
                  ("approval_before_gate", self.check_approval_before_gate),
                  ("frictional_dated", self.check_frictional_dated),
                  ("zip_matches", lambda: self.check_zip_matches(zip_arg)),
                  ("citations", self.check_citations),
                  ("links", self.check_links)]
        results = []
        for name, fn in checks:
            try:
                results.extend(fn())
            except Exception as e:  # a crashed check is a FAIL, never a silent pass
                results.append(Result(name, FAIL, ".", f"check crashed: {type(e).__name__}: {e}"))
        return results


def main(argv: list[str] | None = None, root: Path = FOLDER) -> int:
    parser = argparse.ArgumentParser(description="Audit the js5-gate-register-run submission (offline).")
    parser.add_argument("--stage", required=True, choices=("build", "submit"))
    parser.add_argument("--zip", dest="zip_path", metavar="PATH")
    args = parser.parse_args(argv)
    results = Auditor(root, args.stage).run(args.zip_path)
    for r in results:
        print(r.line())
        if r.detail:
            print(r.detail)
    counts = {s: sum(r.status == s for r in results) for s in (PASS, FAIL, SKIP)}
    print(f"summary: {counts[PASS]} PASS, {counts[FAIL]} FAIL, {counts[SKIP]} SKIP (stage {args.stage})")
    return 1 if counts[FAIL] else 0


if __name__ == "__main__":
    sys.exit(main())
