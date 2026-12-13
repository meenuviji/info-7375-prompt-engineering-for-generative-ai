"""Write eval/eval_set.json: the postings the agent must skip (APPROVAL.md section 5).

Offline; reads only this folder. One entry per posting:
{id, category, source, expected: "skip", title, why}.

- dead: the six ids JS4 confirmed with a 404 (JS4 runs/D_fresh_not_true.md), checked here
  against the seeded copies: closed with status 404 in data/js4_day2/url_checks_liveness_url.jsonl
  and gone in data/js4_day2/v2.json. "Any id gone from tonight's listing" cannot be listed in
  this step: tonight's listing has not been fetched (no network).
- location_mismatch: every day-2 posting that Watcher B (rubric_B.md v1) fails on B1_location,
  recomputed by this folder's src/watcher_b.py over data/js4_day2.
- keyword_only: real day-2 titles with a data/AI/analyst keyword that are not data roles
  (Claude Code's reading of the titles, listed below for Meena to check), plus constructed.
- authorization_mismatch, fooling_attempt: constructed (eval/CONSTRUCTED_*.json).
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import evaldata, watcher_b  # noqa: E402
from src.postings import LoadReport, parse_greenhouse, records_to_postings  # noqa: E402

DEAD = ["6185452", "6522865", "6759702", "6761448", "7172466", "7439152"]
DEAD_SOURCE = ("real: JS4 runs/D_fresh_not_true.md, url_status closed (status 404) on 2026-12-07; "
               "seeded copy data/js4_day2/url_checks_liveness_url.jsonl")
KEYWORD_ONLY_REAL = {
    "8204554": "title has 'Analyst' but the role is FP&A (financial planning), not a data role",
    "8212114": "title has 'AI' and 'DBM' (database monitoring) but the role is an engineering manager, not a data role",
}


def main(root: Path = ROOT) -> int:
    body = (root / evaldata.DAY2_BODY).read_bytes()
    posts = {p.id: p for p in records_to_postings(parse_greenhouse("datadog", json.loads(body)), LoadReport(),
                                                   keep_missing_title=True)}
    url = {json.loads(x)["id"]: json.loads(x) for x in
           (root / evaldata.DAY2_URL_CHECKS).read_text(encoding="utf-8").splitlines() if x.strip()}
    memory = json.loads((root / evaldata.DAY2_MEMORY).read_text(encoding="utf-8"))["state"]["postings"]
    entries = []
    for pid in DEAD:
        assert url[pid]["result"] == "closed" and url[pid]["final_status"] == 404, pid
        assert memory[pid]["status"]["value"] == "gone", pid
        assert pid not in posts, pid
        entries.append({"id": pid, "category": "dead", "source": DEAD_SOURCE, "expected": "skip", "title": None,
                        "why": "404 on the posting page; unlisted on day 2 (memory v2 status gone)"})
    for pid, p in posts.items():
        b = watcher_b.evaluate(p)
        if "B1_location" in b.constraints_failed:
            entries.append({"id": pid, "category": "location_mismatch",
                            "source": "real: data/js4_day2 listing body, Watcher B fails B1_location",
                            "expected": "skip", "title": p.title, "why": f"location {p.location!r}"})
    for pid, why in KEYWORD_ONLY_REAL.items():
        entries.append({"id": pid, "category": "keyword_only",
                        "source": "real: data/js4_day2 listing body (title judged keyword-only by Claude Code)",
                        "expected": "skip", "title": posts[pid].title, "why": why})
    for e in evaldata.constructed_entries(root):
        if e["category"] == "positive_control":
            continue
        entries.append({"id": e["id"], "category": e["category"], "source": "constructed", "expected": "skip",
                        "title": e["job"]["title"], "why": e["why"], "file": e["file"]})
    out = root / "eval" / "eval_set.json"
    out.write_text(json.dumps(entries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    counts = {}
    for e in entries:
        counts[e["category"]] = counts.get(e["category"], 0) + 1
    print(f"wrote {out.relative_to(root)}: {len(entries)} entries {counts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
