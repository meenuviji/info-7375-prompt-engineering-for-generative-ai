"""Deterministic checks (PLAN §1 steps 5a-5e and 9; §3 E11, E12; REVIEW R1, R4, R7, R8,
follow-ups 3 and 4). No network: url_status classifies an already-fetched UrlFetchResult.

Spans are {"field", "start", "end", "quote"} over a field's text:
- "location":         the posting's location.name string;
- "description_text": src/postings.html_to_text(content), the text the filter reads;
- "final_body_text":  html_to_text of a posting page's final response body (url_status).
span_check re-reads the raw body file itself (stdlib json), checks its sha256, extracts the
field again and compares raw_text[start:end] with the quote.
"""

import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

from . import location as loc
from .memory import derive_status  # noqa: F401  (re-exported: the derived-status check)
from .postings import html_to_text

ROOT = Path(__file__).resolve().parent.parent
MARKERS_FILE = ROOT / "config" / "markers_v1.json"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _span(field: str, text: str, start: int, end: int) -> dict:
    return {"field": field, "start": start, "end": end, "quote": text[start:end]}


def _phrase_re(phrase: str) -> str:
    return r"\b" + r"\s+".join(re.escape(w) for w in phrase.split()) + r"\b"


# --- 5a: liveness_listing -------------------------------------------------------------------
def listing_ids(listing_body: bytes) -> set[str]:
    return {str(j["id"]) for j in json.loads(listing_body)["jobs"]}


def liveness_listing(ids, listing_body: bytes) -> dict[str, str]:
    """listed / unlisted for each id, from presence in the listing body (REVIEW R1)."""
    present = listing_ids(listing_body)
    return {pid: ("listed" if pid in present else "unlisted") for pid in ids}


# --- 5a: url_status (REVIEW follow-up 3) -----------------------------------------------------
def load_markers(path: Path = MARKERS_FILE) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return {"version": data["version"], "phrases": data["phrases"]}


def _same_path(a: str, b: str) -> bool:
    """Paths compared exactly, except that one trailing slash is ignored."""
    return urlsplit(a).path.rstrip("/") == urlsplit(b).path.rstrip("/")


def url_status(fetch, markers: dict) -> dict:
    """open / closed / not_checked for one fetch_url result.

    - no response (policy denial, budget, timeout, network error, too many redirects):
      not_checked with that reason code;
    - final status 404 or 410: closed;
    - final status 200: closed if the final path differs from the requested posting path or
      the body text matches a marker phrase, otherwise open;
    - any other final status (403, 429, 500, an unfollowed 3xx, ...): not_checked with
      reason code HTTP_<status>.
    """
    base = {"marker_version": markers["version"], **fetch.to_record()}

    def out(result, reason_code=None, spans=(), **extra):
        # base first, so the classification's own result and reason_code are never overwritten
        return {**base, "result": result, "reason_code": reason_code, "spans": list(spans), **extra}

    if fetch.reason_code:
        return out("not_checked", fetch.reason_code)
    status = fetch.final_status
    if status in (404, 410):
        return out("closed", closed_by=f"status {status}")
    if status != 200:
        return out("not_checked", f"HTTP_{status}")
    if not _same_path(fetch.final_url, fetch.requested_url):
        return out("closed", closed_by="final path differs from requested path")
    text = html_to_text((fetch.body or b"").decode("utf-8", errors="replace"))
    for phrase in markers["phrases"]:
        m = re.search(_phrase_re(phrase), text, re.IGNORECASE)
        if m:
            return out("closed", closed_by=f"marker {phrase!r}",
                       spans=[_span("final_body_text", text, m.start(), m.end())])
    return out("open")


# --- 5b: new_check -------------------------------------------------------------------------
def new_check(posting_id: str, versions_dir: Path, before_version: int) -> dict:
    """new if the id is absent from every memory version 1 .. before_version (D5: never the clock)."""
    for v in range(1, before_version + 1):
        snap = json.loads((Path(versions_dir) / f"v{v}.json").read_text(encoding="utf-8"))
        if posting_id in snap["state"]["postings"]:
            return {"result": "seen", "first_version": v, "versions_compared": before_version}
    return {"result": "new", "first_version": None, "versions_compared": before_version}


# --- 5c: location (O11: reuse src/location.py) ----------------------------------------------
def location_check(posting) -> dict:
    cls, text = loc.classify(posting.location, posting.description)
    if cls == loc.AMBIGUOUS:
        return {"result": cls, "spans": [], "evidence": {"location": posting.location}}
    if text == posting.location:
        span = _span("location", posting.location, 0, len(posting.location))
    else:  # decided by the description's "Available Location(s):" line
        start = posting.description.find(text)
        span = _span("description_text", posting.description, start, start + len(text))
    return {"result": cls, "spans": [span], "evidence": {}}


# --- 5d: sponsorship (O12) -----------------------------------------------------------------
SPONSORSHIP_VERSION = "o12_v1"
NO_SPONSORSHIP = {
    "unable to sponsor": _phrase_re("unable to sponsor"),
    "not able to sponsor": _phrase_re("not able to sponsor"),
    "will not sponsor": _phrase_re("will not sponsor"),
    "without sponsorship": _phrase_re("without sponsorship"),
    "authorized to work ... without": r"\bauthorized\s+to\s+work\b[^.]{0,100}?\bwithout\b",
}
SPONSORSHIP_AVAILABLE = {
    "visa sponsorship available": _phrase_re("visa sponsorship available"),
    "will sponsor": _phrase_re("will sponsor"),
}
# Text about sponsorship that none of the O12 phrases matched is a paraphrase -> "Not checked".
SPONSORSHIP_TOPIC = (r"\bsponsorship\b|\bvisas?\b|\bimmigration\b|\bauthori[sz]ed\s+to\s+work\b"
                     r"|\bwork\s+authori[sz]ation\b"
                     r"|\bsponsor(?:s|ed|ing)?\s+(?:an?\s+|your\s+|any\s+)?(?:visas?|immigration|employment|work)\b")


def _absence(field: str, text: str, version: str) -> dict:
    return {"field": field, "length": len(text), "phrase_list_version": version, "matches": 0}


def sponsorship_check(posting) -> dict:
    text = posting.description
    for result, table in (("no_sponsorship", NO_SPONSORSHIP), ("sponsorship_available", SPONSORSHIP_AVAILABLE)):
        for phrase, rx in table.items():
            m = re.search(rx, text, re.IGNORECASE)
            if m:
                return {"result": result, "phrase": phrase, "phrase_list_version": SPONSORSHIP_VERSION,
                        "spans": [_span("description_text", text, m.start(), m.end())], "evidence": {}}
    m = re.search(SPONSORSHIP_TOPIC, text, re.IGNORECASE)
    if m:
        return {"result": "Not checked", "reason": "sponsorship wording outside the O12 list",
                "phrase_list_version": SPONSORSHIP_VERSION,
                "spans": [_span("description_text", text, m.start(), m.end())], "evidence": {}}
    return {"result": "not_stated", "phrase_list_version": SPONSORSHIP_VERSION, "spans": [],
            "evidence": {"absence": _absence("description_text", text, SPONSORSHIP_VERSION)}}


# --- 5e: pay (O13) ---------------------------------------------------------------------------
PAY_VERSION = "o13_v1"
_CODES = r"USD|CAD|EUR|GBP|AUD|JPY|SGD|INR|BRL|CHF|KRW|NZD"
_AMOUNT = r"\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?|\d+(?:\.\d{1,2})?"
PAY_RANGE = re.compile(
    rf"(?P<sym1>[$€£¥])?\s?(?P<code1>\b(?:{_CODES})\b)?\s?(?P<min>{_AMOUNT})\s?(?P<k1>[kK]\b)?"
    rf"\s*(?:-|–|—|to)\s*"
    rf"(?P<sym2>[$€£¥])?\s?(?P<max>{_AMOUNT})\s?(?P<k2>[kK]\b)?(?:\s?(?P<code2>\b(?:{_CODES})\b))?")
HOURLY = re.compile(r"\bper\s+hour\b|\bhourly\b|\ban\s+hour\b|/\s?h(?:ou)?r\b", re.IGNORECASE)
YEARLY = re.compile(r"\bper\s+year\b|\byearly\b|\bannual(?:ly)?\b|\ba\s+year\b|/\s?y(?:ea)?r\b", re.IGNORECASE)


def _amount(text: str, k: str | None) -> float:
    return float(text.replace(",", "")) * (1000 if k else 1)


def pay_check(posting) -> dict:
    text = posting.description
    ranges = [m for m in PAY_RANGE.finditer(text)
              if m.group("sym1") or m.group("sym2") or m.group("code1") or m.group("code2")]
    if not ranges:
        return {"result": "not_stated", "phrase_list_version": PAY_VERSION, "spans": [],
                "evidence": {"absence": _absence("description_text", text, PAY_VERSION)}}
    m = ranges[0]
    code = m.group("code2") or m.group("code1")
    symbol = m.group("sym1") or m.group("sym2")
    window = text[max(0, m.start() - 100):m.end() + 40]
    period = "hour" if HOURLY.search(window) else ("year" if YEARLY.search(window) else None)
    fields = {"min": _amount(m.group("min"), m.group("k1")), "max": _amount(m.group("max"), m.group("k2")),
              "currency": code or symbol, "period": period, "ranges_found": len(ranges)}
    span = [_span("description_text", text, m.start(), m.end())]
    if code not in (None, "USD") or (code is None and symbol != "$"):
        return {"result": "Not checked", "reason": f"non-USD currency {code or symbol}", "spans": span,
                "phrase_list_version": PAY_VERSION, "evidence": fields}
    if code is None:
        return {"result": "Not checked", "reason": "'$' without a currency code", "spans": span,
                "phrase_list_version": PAY_VERSION, "evidence": fields}
    if period == "hour":
        return {"result": "Not checked", "reason": "hourly pay", "spans": span,
                "phrase_list_version": PAY_VERSION, "evidence": fields}
    return {"result": "pay_stated", "spans": span, "phrase_list_version": PAY_VERSION, "evidence": fields}


# --- span_check (PLAN R4: independent of the producers' decisions) ---------------------------
def raw_field_text(job: dict, field: str) -> str:
    if field == "location":
        name = (job.get("location") or {}).get("name")
        return name if isinstance(name, str) else ""
    if field == "description_text":
        return html_to_text(job.get("content"))
    raise ValueError(f"span_check cannot re-derive field {field!r} from a listing body")


def span_check(span: dict, posting_id: str, raw_path: Path, expected_sha256: str, _cache={}) -> dict:
    raw_path = Path(raw_path)
    key = str(raw_path.resolve())
    if key not in _cache:
        data = raw_path.read_bytes()
        _cache[key] = (sha256_bytes(data), {str(j["id"]): j for j in json.loads(data)["jobs"]})
    sha, jobs = _cache[key]
    if sha != expected_sha256:
        return {"result": "fail", "detail": f"raw file sha256 {sha} != recorded {expected_sha256}"}
    job = jobs.get(str(posting_id))
    if job is None:
        return {"result": "fail", "detail": f"posting {posting_id} not in {raw_path.name}"}
    text = raw_field_text(job, span["field"])
    found = text[span["start"]:span["end"]]
    if found != span["quote"]:
        return {"result": "fail", "detail": f"raw_text[{span['start']}:{span['end']}] == {found!r}, "
                                            f"quote is {span['quote']!r}"}
    return {"result": "pass", "detail": None}


# --- summary_recount (PLAN step 9 / E16, E19, E20) --------------------------------------------
METRIC = re.compile(r"^- `(?P<key>[A-Za-z0-9_.]+)`: (?P<value>-?\d+)\s*$")
# A number claim is a run of digits not attached to a letter, digit or underscore, so
# identifiers such as A1, O15, filter_v3 or run_day1_checks.py are not counted as numbers.
STANDALONE_NUMBER = re.compile(r"(?<![A-Za-z0-9_])\d+(?:[.,]\d+)*(?![A-Za-z0-9_])")
SOURCE = re.compile(r"^- (?P<name>raw|filter_A|rubric_B|checks|trace|diff): (?P<path>\S+)\s*$")


def _parse_summary(text: str):
    sources, metrics, stray = {}, [], []
    section = None
    for n, line in enumerate(text.splitlines(), 1):
        if n == 1 and line.startswith("PLANTED ERROR:"):
            continue
        if line.startswith("## "):
            section = line[3:].strip().lower()
            continue
        if section == "sources":
            m = SOURCE.match(line)
            if m:
                sources[m["name"]] = m["path"]
            continue
        m = METRIC.match(line)
        if m and section == "numbers":
            metrics.append((n, m["key"], int(m["value"])))
        elif STANDALONE_NUMBER.search(line):
            stray.append((n, line))
    return sources, metrics, stray


# Results each producer can give; a summary may claim 0 for any of them.
KNOWN_RESULTS = {
    "watcher_a": ("KEPT", "REJECTED", "CANNOT_TELL"),
    "watcher_b": ("keep", "reject", "cannot_tell"),
    "location": (loc.US, loc.NON_US, loc.AMBIGUOUS),
    "sponsorship": ("no_sponsorship", "sponsorship_available", "not_stated", "Not_checked"),
    "pay": ("pay_stated", "not_stated", "Not_checked"),
    "span_check": ("pass", "fail"),
    "liveness_listing": ("listed", "unlisted"),
    "liveness_url": ("open", "closed", "not_checked"),
    "derived_status": ("live", "gone", "disputed"),
    "new": ("new", "seen"),
}


def _recompute(sources: dict, root: Path) -> dict:
    vals: dict[str, int] = {}

    def path(name):
        return root / sources[name]

    if "raw" in sources:
        vals["postings.total"] = len(json.loads(path("raw").read_bytes())["jobs"])
    kept = set()
    if "filter_A" in sources:
        with open(path("filter_A"), newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        counts = Counter(r["decision"] for r in rows)
        for d in set(KNOWN_RESULTS["watcher_a"]) | set(counts):
            vals[f"watcher_a.{d}"] = counts.get(d, 0)
        vals["watcher_a.rows"] = len(rows)
        kept |= {r["id"] for r in rows if r["decision"] == "KEPT"}
    if "rubric_B" in sources:
        with open(path("rubric_B"), newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        counts = Counter(r["decision"] for r in rows)
        for d in set(KNOWN_RESULTS["watcher_b"]) | set(counts):
            vals[f"watcher_b.{d}"] = counts.get(d, 0)
        vals["watcher_b.rows"] = len(rows)
        kept |= {r["id"] for r in rows if r["decision"] == "keep"}
    if "filter_A" in sources and "rubric_B" in sources:
        vals["kept_by_a_or_b"] = len(kept)
    if "checks" in sources:
        rows = [json.loads(x) for x in path("checks").read_text(encoding="utf-8").splitlines() if x.strip()]
        vals["checks.rows"] = len(rows)
        counts = Counter((r["check"], r["result"].replace(" ", "_")) for r in rows)
        for check in {r["check"] for r in rows}:
            for result in set(KNOWN_RESULTS.get(check, ())) | {res for (c, res) in counts if c == check}:
                vals[f"checks.{check}.{result}"] = counts.get((check, result), 0)
        for check in {r["check"] for r in rows}:
            vals[f"checks.{check}.postings"] = len({r["id"] for r in rows if r["check"] == check})
    if "trace" in sources:
        events = [json.loads(x) for x in path("trace").read_text(encoding="utf-8").splitlines() if x.strip()]
        vals["trace.events"] = len(events)
        vals["trace.stops"] = sum(e.get("event") == "stop" for e in events)
    if "diff" in sources:
        diff = json.loads(path("diff").read_text(encoding="utf-8"))
        for k in ("new", "gone", "unchanged", "field_changes"):
            if k in diff:
                vals[f"diff.{k}"] = len(diff[k])
    return vals


def summary_recount(summary_path: Path, root: Path = ROOT) -> tuple[bool, list[str]]:
    """Recompute every number in the summary from the files its Sources section names.
    Returns (passed, report lines). A number outside the Numbers section, a key with no
    recompute rule, or a differing value makes it FAIL."""
    sources, metrics, stray = _parse_summary(Path(summary_path).read_text(encoding="utf-8"))
    lines = [f"summary: {summary_path}", "sources: " + ", ".join(f"{k}={v}" for k, v in sorted(sources.items()))]
    try:
        recomputed = _recompute(sources, Path(root))
    except (OSError, KeyError, ValueError) as e:
        return False, lines + [f"RESULT: FAIL (could not read a source file: {e})"]
    problems = 0
    for n, key, value in metrics:
        if key not in recomputed:
            problems += 1
            lines.append(f"MISMATCH line {n} `{key}`: claim value {value} vs recomputed value "
                         f"(none: no recompute rule or source)")
        elif recomputed[key] != value:
            problems += 1
            lines.append(f"MISMATCH line {n} `{key}`: claim value {value} vs recomputed value {recomputed[key]}")
        else:
            lines.append(f"ok       line {n} `{key}`: claim value {value} == recomputed value {recomputed[key]}")
    for n, text in stray:
        problems += 1
        lines.append(f"UNCHECKED line {n}: a number outside the Numbers section: {text.strip()}")
    if not metrics:
        problems += 1
        lines.append("no numbers found in a Numbers section")
    lines.append(f"RESULT: {'FAIL' if problems else 'PASS'} ({len(metrics)} numbers checked, {problems} problems)")
    return problems == 0, lines
