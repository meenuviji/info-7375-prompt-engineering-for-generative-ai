"""Watcher B: the rubric_B.md v1 explicit-constraint rubric (D2, O8; REVIEW R8, follow-up 4).

Precedence (follow-up 4): reject if any constraint fails with its evidence; otherwise
cannot_tell if any constraint is Not checked; otherwise keep.

Not independent of checks 5c-5e (REVIEW R4): each constraint calls the same function in
src/checks.py that the location / sponsorship / pay checks use.
"""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import checks
from . import location as loc

ROOT = Path(__file__).resolve().parent.parent
RUBRIC_FILE = ROOT / "rubric_B.md"
RUBRIC_VERSION = "v1"


class RubricMismatch(Exception):
    """PLAN §4: RUBRIC_MISMATCH."""


def rubric_version(path: Path = RUBRIC_FILE) -> str:
    m = re.search(r"^Version:\s*(\S+)", Path(path).read_text(encoding="utf-8"), re.MULTILINE)
    return m.group(1) if m else ""


def require_rubric(path: Path = RUBRIC_FILE) -> None:
    found = rubric_version(path) if Path(path).exists() else "(file missing)"
    if found != RUBRIC_VERSION:
        raise RubricMismatch(f"RUBRIC_MISMATCH: expected {RUBRIC_VERSION}, found {found}")


@dataclass
class BResult:
    decision: str
    constraints_failed: list = field(default_factory=list)
    constraints_not_checked: list = field(default_factory=list)
    spans: dict = field(default_factory=dict)             # constraint -> [span]
    absence_evidence: dict = field(default_factory=dict)  # constraint -> absence record

    def row(self, posting_id: str) -> dict:
        return {"id": posting_id, "decision": self.decision,
                "constraints_failed": ";".join(self.constraints_failed),
                "constraints_not_checked": ";".join(self.constraints_not_checked),
                "spans": json.dumps(self.spans, ensure_ascii=False, sort_keys=True),
                "absence_evidence": json.dumps(self.absence_evidence, sort_keys=True),
                "rubric_version": RUBRIC_VERSION}


def constraint_outcomes(posting) -> dict:
    """B1-B3 -> (outcome, check result). outcome is pass / fail / not_checked."""
    location = checks.location_check(posting)
    sponsorship = checks.sponsorship_check(posting)
    pay = checks.pay_check(posting)
    b1 = {loc.US: "pass", loc.NON_US: "fail", loc.AMBIGUOUS: "not_checked"}[location["result"]]
    b2 = {"no_sponsorship": "fail", "sponsorship_available": "pass", "not_stated": "pass",
          "Not checked": "not_checked"}[sponsorship["result"]]
    b3 = {"pay_stated": "pass", "not_stated": "fail", "Not checked": "not_checked"}[pay["result"]]
    return {"B1_location": (b1, location), "B2_no_sponsorship_phrase": (b2, sponsorship),
            "B3_pay_range": (b3, pay)}


def decide(outcomes: dict) -> BResult:
    res = BResult(decision="")
    for name, (outcome, check) in outcomes.items():
        if check.get("spans"):
            res.spans[name] = check["spans"]
        if "absence" in check.get("evidence", {}):
            res.absence_evidence[name] = check["evidence"]["absence"]
        if outcome == "fail":
            if not (check.get("spans") or "absence" in check.get("evidence", {})):
                raise ValueError(f"{name} failed without evidence")
            res.constraints_failed.append(name)
        elif outcome == "not_checked":
            res.constraints_not_checked.append(name)
    if res.constraints_failed:
        res.decision = "reject"
    elif res.constraints_not_checked:
        res.decision = "cannot_tell"
    else:
        res.decision = "keep"
    return res


def evaluate(posting) -> BResult:
    return decide(constraint_outcomes(posting))
