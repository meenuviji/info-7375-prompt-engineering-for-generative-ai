"""Run limits, read only from config/run.json (PLAN §5, O30, O31; REVIEW R5).

No limit has a default in code: a missing or wrongly typed key stops the run instead of
silently falling back to a number. Only Meena changes config/run.json (D7, O31).
"""

import json
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUN_CONFIG = ROOT / "config" / "run.json"

LIMIT_KEYS = ("max_requests_per_board", "max_total_requests", "max_wall_clock_seconds",
              "request_timeout_seconds")


class RunConfigError(Exception):
    pass


@dataclass(frozen=True)
class RunConfig:
    board: str
    max_requests_per_board: int
    max_total_requests: int
    max_wall_clock_seconds: int
    request_timeout_seconds: int
    allowed_hosts: frozenset


def load(path: Path = RUN_CONFIG) -> RunConfig:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    for key in LIMIT_KEYS:
        value = data.get(key)
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise RunConfigError(f"{path}: {key} must be a positive integer, found {value!r}")
    return RunConfig(
        board=data["board"],
        allowed_hosts=frozenset(e["host"] for e in data["allow_list"]),
        **{key: data[key] for key in LIMIT_KEYS},
    )
