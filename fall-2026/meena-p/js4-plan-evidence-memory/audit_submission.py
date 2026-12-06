#!/usr/bin/env python3
"""Submission auditor for js4-plan-evidence-memory.

Checks the submission's files and git history, not the agent. Python 3.12, standard
library only, offline. Every git call is `git -C <folder> ... -- .`, and every file read
is resolved (following symlinks) and refused if it lands outside the folder. The auditor
never writes anything.

Usage: python audit_submission.py --stage build|submit [--zip PATH]

Each result line is: STATUS  check  path  reason. Exit 0 only if no line is FAIL.
In build stage a required file that does not exist yet is SKIP; in submit stage it is FAIL.

Checks: required_files, commit_named_paths, plan_frozen, frictional_dated, zip_matches,
citations (the brief is saved in prompts/01_audit_submission.md).
"""

from __future__ import annotations

import argparse
import datetime
import difflib
import posixpath
import re
import subprocess
import sys
import unicodedata
import zipfile
from dataclasses import dataclass
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
ZIP_PREFIX = "js4-plan-evidence-memory/"

REQUIRED_FILES = ("README.md", "PLAN.md", "REVIEW.md", "PREMORTEM.md", "EVIDENCE_MATRIX.md",
                  "SIGNOFF.md", "SOURCES.md", "FRICTIONAL.md")
EMPTY_EXEMPT = ".gitkeep"
ALLOW_FILE = "audit_allow.txt"
CITING_FILES = ("SIGNOFF.md", "EVIDENCE_MATRIX.md", "README.md")
UNFROZEN_PREFIX = "## 7."
FORBIDDEN_DIRS = (".venv", "__pycache__", ".pytest_cache")
FORBIDDEN_NAMES = (".env", ".DS_Store")

PASS, FAIL, SKIP = "PASS", "FAIL", "SKIP"

# A path-like token: path characters only, ending in one of the listed extensions.
# A token with ":" (a URL scheme such as https:) can never match.
PATH_TOKEN = re.compile(r"[A-Za-z0-9_.\-/]+\.(?:md|py|jsonl|json|csv|txt|patch|toml|yml|yaml)")
TOKEN_SPLIT = re.compile(r"[\s`'\"()\[\]{}<>,;|]+")
TRAILING_PUNCT = ".,:;!?"
FROZEN_MARKER = "Frozen at the review commit"
FROZEN_HASH = re.compile(r"Frozen at the review commit\s+([0-9a-fA-F]{7,40})(?![0-9A-Za-z])")
DATED_HEADING = re.compile(r"^## (\d{4}-\d{2}-\d{2})(?!\d)")
HEX_TOKEN = re.compile(r"(?<![0-9A-Za-z])[0-9a-fA-F]{7,40}(?![0-9A-Za-z])")
PROMPTS_PATH = re.compile(r"(?<![\w./-])prompts/[\w./-]*[\w-]")
RUNS_PATH = re.compile(r"(?<![\w./-])runs/[^\s`'\"()\[\]{}<>,;|]+")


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


def keyed(sections):
    """Key sections by heading plus occurrence number, so duplicate headings stay distinct."""
    seen: dict[str, int] = {}
    out = {}
    for heading, lines in sections:
        n = seen.get(heading, 0)
        seen[heading] = n + 1
        out[(heading, n)] = lines
    return out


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

    # --- 3. plan_frozen --------------------------------------------------------------------
    def check_plan_frozen(self) -> list[Result]:
        c = "plan_frozen"
        text = self.read_text("PLAN.md")
        if text is None:
            return [Result(c, SKIP, "PLAN.md", "PLAN.md does not exist")]
        marker_lines = [ln for ln in text.splitlines() if FROZEN_MARKER in ln]
        hashes = list(dict.fromkeys(m.group(1) for ln in marker_lines if (m := FROZEN_HASH.search(ln))))
        if not marker_lines:
            return [Result(c, SKIP, "PLAN.md", f'no "{FROZEN_MARKER} <hash>" line')]
        if not hashes:
            return [Result(c, SKIP, "PLAN.md", f'"{FROZEN_MARKER}" line has no 7-40 hex hash')]
        if len(hashes) > 1:
            return [Result(c, FAIL, "PLAN.md", f"more than one frozen commit named: {', '.join(hashes)}")]
        rev = hashes[0]
        if not self.is_commit(rev):
            return [Result(c, FAIL, "PLAN.md", f"frozen commit {rev} is not a commit in this repository")]
        code, frozen_text, err = self.git("show", f"{rev}:./PLAN.md")
        if code != 0:
            return [Result(c, FAIL, "PLAN.md", f"PLAN.md does not exist at frozen commit {rev}")]
        frozen = {k: v for k, v in keyed(split_sections(frozen_text)).items()
                  if not k[0].startswith(UNFROZEN_PREFIX)}
        current = {k: v for k, v in keyed(split_sections(text)).items()
                   if not k[0].startswith(UNFROZEN_PREFIX)}
        out = []
        for key in list(frozen) + [k for k in current if k not in frozen]:
            before, after = frozen.get(key, []), current.get(key, [])
            if before == after:
                continue
            what = ("removed since" if not after else "added since" if not before else "changed since")
            diff = "\n".join(difflib.unified_diff(before, after, f"PLAN.md@{rev}", "PLAN.md (working tree)",
                                                  lineterm=""))
            out.append(Result(c, FAIL, "PLAN.md", f'section "{key[0]}" {what} {rev}', diff))
        return out or [Result(c, PASS, "PLAN.md", f"{len(frozen)} frozen section(s) unchanged since {rev} "
                                                  f"({UNFROZEN_PREFIX} excluded)")]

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
        for doc in CITING_FILES:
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
            return [Result(c, SKIP, ", ".join(CITING_FILES), "none of these files exists yet")]
        return out or [Result(c, PASS, ", ".join(d for d in CITING_FILES if self.read_text(d) is not None),
                              f"{count} runs/ citation(s), all exist and are non-empty")]

    # --- run -------------------------------------------------------------------------------
    def run(self, zip_arg: str | None = None) -> list[Result]:
        checks = [("required_files", self.check_required_files),
                  ("commit_named_paths", self.check_commit_named_paths),
                  ("plan_frozen", self.check_plan_frozen),
                  ("frictional_dated", self.check_frictional_dated),
                  ("zip_matches", lambda: self.check_zip_matches(zip_arg)),
                  ("citations", self.check_citations)]
        results = []
        for name, fn in checks:
            try:
                results.extend(fn())
            except Exception as e:  # a crashed check is a FAIL, never a silent pass
                results.append(Result(name, FAIL, ".", f"check crashed: {type(e).__name__}: {e}"))
        return results


def main(argv: list[str] | None = None, root: Path = FOLDER) -> int:
    parser = argparse.ArgumentParser(description="Audit the js4-plan-evidence-memory submission (offline).")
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
