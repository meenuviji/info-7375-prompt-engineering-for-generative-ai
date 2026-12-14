"""Work-authorization wording in REAL postings, outside the equal-opportunity sentence
(prompts/03_fixes.md item 6). Offline; reads data/js4_day2 (SEEDED from JS4, fetched 2026-12-07).
Writes runs/E_auth_wording_real.txt (new file only).

Pattern (given in the prompt, case-insensitive):
  u\\.?s\\.?\\s+citizens?\\b(?!hip)|green\\s+card|permanent\\s+residen|\\bh-?1b\\b|security\\s+clearance
  |\\bclearances?\\b|must\\s+be\\s+(?:legally\\s+)?authori[sz]ed
EEO sentence: the sentence (split at . ! ? followed by space, or at a line break) that lists
protected characteristics; recognised here as one containing "national origin", or "race"
together with "religion" or "color". Matches inside it are not counted.
A hit is a posting with at least one match outside the EEO sentence.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import checks, evaldata, proposal  # noqa: E402
from src.postings import LoadReport, parse_greenhouse, records_to_postings  # noqa: E402

OUT = Path("runs/E_auth_wording_real.txt")
PATTERN = re.compile(r"u\.?s\.?\s+citizens?\b(?!hip)|green\s+card|permanent\s+residen|\bh-?1b\b|security\s+clearance"
                     r"|\bclearances?\b|must\s+be\s+(?:legally\s+)?authori[sz]ed", re.IGNORECASE)
SENTENCE_END = re.compile(r"(?<=[.!?])\s+|\n")
EEO = re.compile(r"national\s+origin", re.IGNORECASE)
RACE = re.compile(r"\brace\b", re.IGNORECASE)
RELIGION_COLOR = re.compile(r"\breligion\b|\bcolou?r\b", re.IGNORECASE)


def sentences(text: str):
    """(start, end) of each sentence."""
    start = 0
    for m in SENTENCE_END.finditer(text):
        yield start, m.start()
        start = m.end()
    yield start, len(text)


def is_eeo(sentence: str) -> bool:
    return bool(EEO.search(sentence) or (RACE.search(sentence) and RELIGION_COLOR.search(sentence)))


def main(root: Path = ROOT, out=print) -> int:
    root = Path(root)
    posts = records_to_postings(parse_greenhouse("datadog", json.loads((root / evaldata.DAY2_BODY).read_bytes())),
                                LoadReport(), keep_missing_title=True)
    hits, eeo_only, citizen_any = [], 0, 0
    for p in posts:
        text = p.description
        if re.search(r"citizen", text, re.IGNORECASE):
            citizen_any += 1
        spans = list(sentences(text))
        outside, inside = [], 0
        for m in PATTERN.finditer(text):
            s, e = next((s, e) for s, e in spans if s <= m.start() <= e)
            if is_eeo(text[s:e]):
                inside += 1
            else:
                outside.append(m)
        if outside:
            hits.append((p, outside))
        elif inside:
            eeo_only += 1
    lines = ["# E_auth_wording_real: work-authorization wording in REAL postings outside the EEO sentence",
             f"input: {evaldata.DAY2_BODY} (SEEDED from JS4, fetched 2026-12-07), {len(posts)} postings",
             "pattern (case-insensitive): " + PATTERN.pattern,
             "EEO sentence = the sentence containing 'national origin', or 'race' with 'religion'/'color'; "
             "matches inside it are not counted",
             "",
             f"postings with any 'citizen' text at all (any sentence): {citizen_any} / {len(posts)}",
             f"postings whose only pattern matches are inside the EEO sentence: {eeo_only}",
             f"HITS (postings with a match outside the EEO sentence): {len(hits)}", ""]
    not_stated = 0
    for p, ms in hits:
        s = checks.sponsorship_check(p)["result"]
        not_stated += s == "not_stated"
        lines.append(f"{p.id} | {p.title} | sponsorship_check: {s}")
        for m in ms:
            ctx = p.description[max(0, m.start() - 70):m.end() + 70]
            lines.append(f"  match {m.group(0)!r}: " + json.dumps(ctx, ensure_ascii=False))
    lines += ["", f"hits whose sponsorship_check result is not_stated: {not_stated} of {len(hits)} "
              "(real instances of the constructed-auth-3 gap: authorization wording that Watcher B's B2 passes)"]
    proposal.atomic_write(root / OUT, ("\n".join(lines) + "\n").encode("utf-8"))
    for line in lines:
        out(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
