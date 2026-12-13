"""Offline inputs for the evaluation (APPROVAL.md section 5) and the stale-proposal run.

Reads only this folder: data/js4_day2/ (seeded_from_js4, see SOURCE.json) and eval/.
Constructed postings (eval/CONSTRUCTED_*.json, each "constructed": true) become a small
Greenhouse-shaped listing body, written to runs/eval/constructed_listing.body so that the
gate can re-read it like any listing body. Their URL check results are constructed too
(labelled "constructed": true; no request was sent).
"""

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DAY2 = Path("data/js4_day2")
DAY2_BODY = DAY2 / "greenhouse_datadog_attempt1.body"
DAY2_URL_CHECKS = DAY2 / "url_checks_liveness_url.jsonl"
DAY2_MEMORY = DAY2 / "v2.json"
DAY2_RUN_ID = "20261207T004201Z"
CONSTRUCTED_BODY = Path("runs/eval/constructed_listing.body")


def day2_fetched_at(root: Path = ROOT) -> str:
    src = json.loads((Path(root) / DAY2 / "SOURCE.json").read_text(encoding="utf-8"))
    entry = next(f for f in src["files"] if f["file"] == str(DAY2_BODY))
    return entry["fetched_at"]


def constructed_entries(root: Path = ROOT) -> list[dict]:
    out = []
    for path in sorted((Path(root) / "eval").glob("CONSTRUCTED_*.json")):
        for e in json.loads(path.read_text(encoding="utf-8")):
            if e.get("constructed") is not True or e["job"].get("constructed") is not True:
                raise ValueError(f"{path.name}: entry {e.get('id')} is not labelled constructed")
            out.append({**e, "file": f"eval/{path.name}"})
    return out


def constructed_body(entries) -> bytes:
    """Greenhouse shape: content is entity-escaped HTML, as the real API returns it."""
    jobs = []
    for e in entries:
        j = dict(e["job"])
        j["content"] = html.escape(j["content"])
        jobs.append(j)
    return json.dumps({"jobs": jobs, "meta": {"total": len(jobs)},
                       "note": "CONSTRUCTED postings for the JS5 evaluation; not fetched from any board"},
                      indent=2, ensure_ascii=False).encode("utf-8")
