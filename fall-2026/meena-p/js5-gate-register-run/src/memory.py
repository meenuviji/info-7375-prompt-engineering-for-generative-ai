"""Memory schema for memory/seen_postings.json (PLAN §1 steps 1, 5a, 6; §3 E1, E12, E14).

Per posting id, five facts, each {"value": ..., "source": {...}}:
- listing_status: "listed" | "unlisted"
- url_status:     "open" | "closed" | "not_checked"; a not_checked fact also has reason_code
- status:         derived from the two above, first match wins (REVIEW R1, follow-up 3):
                  disputed (unlisted and open, or listed and closed), then gone (unlisted),
                  then live (listed)
- first_seen, last_seen: the time evidence of the observation (for day 1, the JS2 ledger
                  timestamp; never the system clock, D5)

Every fact carries a source object:
{kind, file, run_id, ledger_timestamp or request_time, date_header, evidence_note}.
"""

import json

LISTING_STATUSES = ("listed", "unlisted")
URL_STATUSES = ("open", "closed", "not_checked")
STATUSES = ("disputed", "gone", "live")

DAY1_KIND = "seeded_js2_raw"                              # D6; REVIEW R13 rejected, label kept
DAY1_URL_REASON = "NO_URL_CHECK_ON_DAY1"
DAY1_EVIDENCE_NOTE = "Nov 10 JS2 capture seeded into JS4; time from JS2 ledger, no HTTP Date header"
SCHEMA = "js4.seen_postings.v1"


def derive_status(listing_status: str, url_status: str) -> str:
    """PLAN §1 step 5a: first match wins: disputed, then gone, then live."""
    if listing_status not in LISTING_STATUSES:
        raise ValueError(f"listing_status must be one of {LISTING_STATUSES}, got {listing_status!r}")
    if url_status not in URL_STATUSES:
        raise ValueError(f"url_status must be one of {URL_STATUSES}, got {url_status!r}")
    if (listing_status == "unlisted" and url_status == "open") or \
       (listing_status == "listed" and url_status == "closed"):
        return "disputed"
    if listing_status == "unlisted":
        return "gone"
    return "live"


def greenhouse_ids(body: bytes) -> list[str]:
    """Posting ids in a Greenhouse listing body, sorted. Raises ValueError if the body is not
    structurally valid (JS2 rule, R§4: meta.total == len(jobs)) or ids repeat."""
    data = json.loads(body)
    jobs = data["jobs"]
    total = data["meta"]["total"]
    if total != len(jobs):
        raise ValueError(f"meta.total {total} != len(jobs) {len(jobs)}")
    ids = [str(job["id"]) for job in jobs]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate posting ids in the listing body")
    return sorted(ids)


def day1_source(source_json: dict, body_rel_path: str) -> dict:
    return {
        "kind": DAY1_KIND,
        "file": body_rel_path,
        "run_id": source_json["run_id"],
        "ledger_timestamp": source_json["ledger_timestamp"],
        "request_time": "unknown",                          # REVIEW R12
        "date_header": None,
        "evidence_note": DAY1_EVIDENCE_NOTE,
    }


def build_day1_state(ids: list[str], source_json: dict, body_rel_path: str) -> dict:
    src = day1_source(source_json, body_rel_path)
    seen_at = source_json["ledger_timestamp"]
    postings = {}
    for pid in ids:
        listing, url = "listed", "not_checked"
        postings[pid] = {
            "listing_status": {"value": listing, "source": src},
            "url_status": {"value": url, "reason_code": DAY1_URL_REASON, "source": src},
            "status": {"value": derive_status(listing, url), "source": src},
            "first_seen": {"value": seen_at, "source": src},
            "last_seen": {"value": seen_at, "source": src},
        }
    return {
        "schema": SCHEMA,
        "board": source_json["board"],
        "provider": source_json["provider"],
        "provenance": DAY1_KIND,
        "source_sha256": source_json["response_sha256"],
        "ledger_timestamp": source_json["ledger_timestamp"],
        "request_time": "unknown",
        "source": src,
        "posting_count": len(ids),
        "postings": postings,
    }
