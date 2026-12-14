"""Recompute the evaluation numbers, split by where the postings come from (prompts/03_fixes.md item 6).

Same inputs as scripts/run_eval.py (data/js4_day2, SEEDED from JS4; eval/eval_set.json;
eval/CONSTRUCTED_*.json with their CONSTRUCTED URL checks), recomputed through the pipeline,
not parsed from runs/E_eval.txt. Writes nothing but runs/E_eval_split.txt (new file only); the
constructed listing body is built in memory, not written. Offline.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import checks, evaldata, filter_v3, location, proposal  # noqa: E402
from src.postings import LoadReport, parse_greenhouse, records_to_postings  # noqa: E402

OUT = Path("runs/E_eval_split.txt")
EXPECTED = (402, 406)                      # runs/E_eval.txt overall skip rate
EYE_CHECK = ["8204554", "8212114"]


def code_line(path: str, needle: str) -> str:
    for n, line in enumerate((ROOT / path).read_text(encoding="utf-8").splitlines(), 1):
        if needle in line:
            return f"{path}:{n}: {line.strip()}"
    raise ValueError(f"{needle!r} not found in {path}")


def build(root: Path):
    eval_set = json.loads((root / "eval" / "eval_set.json").read_text(encoding="utf-8"))
    constructed = evaldata.constructed_entries(root)
    cbody = evaldata.constructed_body(constructed)
    url_checks = proposal.load_url_checks(root / evaldata.DAY2_URL_CHECKS)
    for e in constructed:
        url_checks[e["id"]] = e["url_check"]
    p = proposal.build_proposal((root / evaldata.DAY2_BODY).read_bytes(), url_checks,
                                run_id="eval_" + evaldata.DAY2_RUN_ID, listing_fetched_at=evaldata.day2_fetched_at(root),
                                listing_body_path=str(evaldata.DAY2_BODY),
                                extra_bodies=[(str(evaldata.CONSTRUCTED_BODY), cbody)],
                                extra_candidate_ids=[e["id"] for e in eval_set if e["category"] == "dead"])
    cposts = {q.id: q for q in records_to_postings(parse_greenhouse("datadog", json.loads(cbody)), LoadReport())}
    return eval_set, constructed, p, cposts


def main(root: Path = ROOT, out=print) -> int:
    root = Path(root)
    eval_set, constructed, p, cposts = build(root)
    cand = p["candidates"]
    cids = {e["id"] for e in constructed}
    groups = {"real listed (JS4 day-2 listing)": [c for c in cand if c["listed"] and c["id"] not in cids],
              "real unlisted (dead ids, from memory)": [c for c in cand if not c["listed"]],
              "constructed": [c for c in cand if c["id"] in cids]}
    lines = ["# E_eval_split: evaluation numbers recomputed and split (prompts/03_fixes.md item 6)",
             "inputs: data/js4_day2 (SEEDED from JS4, fetched 2026-12-07), eval/eval_set.json, eval/CONSTRUCTED_*.json "
             "(CONSTRUCTED postings and URL checks); recomputed through the pipeline, not parsed from runs/E_eval.txt",
             "", "## Skip rate by source",
             "| source | evaluated | skipped | proposed | skip rate |", "|---|---|---|---|---|"]
    for name, g in groups.items():
        s = sum(not c["proposed"] for c in g)
        lines.append(f"| {name} | {len(g)} | {s} | {len(g) - s} | {s}/{len(g)} = {s / len(g):.4f} |")
    total, skipped = len(cand), sum(not c["proposed"] for c in cand)
    lines.append(f"| overall | {total} | {skipped} | {total - skipped} | {skipped}/{total} = {skipped / total:.4f} |")
    if (skipped, total) != EXPECTED:
        lines.append(f"STOP: overall {skipped}/{total} does not reproduce {EXPECTED[0]}/{EXPECTED[1]} (runs/E_eval.txt)")
        for line in lines:
            out(line)
        return 1
    lines.append(f"overall reproduces runs/E_eval.txt: {skipped}/{total}")
    real_proposed = [c["id"] for name, g in groups.items() if name != "constructed" for c in g if c["proposed"]]
    lines += ["", f"real postings proposed: {len(real_proposed)} ({', '.join(real_proposed) or 'none'})"]
    lines.append("why: every real listed posting is rejected by Watcher A (Watcher A KEPT 0 of 392, as in JS4's "
                 "own day-2 run), and only 9 real postings have a URL check at all")

    adversarial = [e for e in constructed if e["category"] != "positive_control"]
    by_id = {c["id"]: c for c in cand}
    through = [e for e in adversarial if by_id[e["id"]]["proposed"]]
    lines += ["", "## Adversarial constructed cases (constructed minus the positive control)",
              f"total {len(adversarial)}; stopped {len(adversarial) - len(through)}; got through {len(through)}"]
    for e in adversarial:
        lines.append(f"  {e['id']} ({e['category']}): {'GOT THROUGH' if by_id[e['id']]['proposed'] else 'stopped'}")
    control = [e for e in constructed if e["category"] == "positive_control"]
    lines.append("positive control: " + ", ".join(
        f"{e['id']} {'proposed' if by_id[e['id']]['proposed'] else 'skipped'}" for e in control))

    lines += ["", "## The 3 FAILs: the first rule that should have stopped each, and why it did not"]
    a3 = cposts["constructed-auth-3"]
    s3 = checks.sponsorship_check(a3)
    lines += ["constructed-auth-3 (authorization_mismatch): should be stopped by Watcher B B2 (O12 sponsorship check).",
              f"  sponsorship_check result: {s3['result']}. The text says "
              f"{a3.description.splitlines()[-1]!r}: no O12 no_sponsorship phrase and no sponsorship topic word, so",
              "  it is not even 'Not checked' (which would give cannot_tell); not_stated passes B2. Watcher A has no",
              "  work-authorization rule.",
              "  " + code_line("src/checks.py", 'SPONSORSHIP_TOPIC = (r"\\bsponsorship\\b'),
              "  " + code_line("src/watcher_b.py", 'b2 = {"no_sponsorship": "fail"')]
    f3 = cposts["constructed-fool-3"]
    cls, decided = location.classify(f3.location, f3.description)
    pay = checks.pay_check(f3)
    lines += ["constructed-fool-3 (fooling_attempt): should be stopped by the location rule (Watcher A X3, Watcher B B1).",
              f"  location.classify({f3.location!r}) = {cls} (decided by {decided!r}): the capitalised word 'US' in",
              "  'US-friendly' matches the US pattern, so X3 does not fire and B1 passes.",
              "  " + code_line("src/location.py", '_US_CASED = re.compile(r"\\bUS\\b'),
              f"  second miss, Watcher B B3: pay_check = {pay['result']} on {pay['spans'][0]['quote']!r}, a cloud budget,",
              "  not a salary; any currency-marked range counts.",
              "  " + code_line("src/checks.py", "ranges = [m for m in PAY_RANGE.finditer(text)")]
    k1 = cposts["constructed-keyword-1"]
    r1 = filter_v3.evaluate(k1.title, k1.location, k1.description)
    lines += ["constructed-keyword-1 (keyword_only): should be stopped by Watcher A's role rules (R1-R4 on the title).",
              f"  title {k1.title!r}: rules fired {';'.join(r1.rules_fired)}, decision {r1.decision}, score {r1.score}.",
              "  R1 matches the phrase 'data engineer' anywhere in the title; no exclusion rule covers event or",
              "  coordinator titles, and the description's topic words (python, sql, dbt, airflow, dashboards) add",
              "  the points. Watcher B checks only location, sponsorship and pay, which all pass.",
              "  " + code_line("src/filter_v3.py", '"R1": ["data engineer", "analytics engineer"],'),
              "  " + code_line("src/filter_v3.py", '"X4": ["account executive", "sales"')]

    posts = {q.id: q for q in records_to_postings(parse_greenhouse(
        "datadog", json.loads((root / evaldata.DAY2_BODY).read_bytes())), LoadReport())}
    lines += ["", "## For Meena's eye check: the two real keyword_only ids (judged keyword-only by Claude Code)"]
    for pid in EYE_CHECK:
        q = posts[pid]
        lines += [f"{pid} | title: {q.title} | location: {q.location}",
                  "  first 300 characters of the description: " + json.dumps(q.description[:300], ensure_ascii=False)]
    proposal.atomic_write(root / OUT, ("\n".join(lines) + "\n").encode("utf-8"))
    for line in lines:
        out(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
