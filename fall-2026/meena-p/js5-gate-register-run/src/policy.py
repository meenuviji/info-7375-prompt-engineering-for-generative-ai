"""The single choke point for network and file access, and the permission policy.
Copied into JS4 from JS2 src/policy.py (5312b33); see src/COPIED_FROM.md for the changes.

Every network call goes through GuardedIO.send(), which calls
SecurityPolicy.validate_network_request(). Every file read goes through
SecurityPolicy.validate_file_read() (the run config also through
validate_config_path()), and every file write or directory creation goes through
SecurityPolicy.validate_file_write().

Policy (JS2 GATE.md 9.5, 9.9, 9.10; JS4 PLAN §1 allow-list, O10). Every check is default
deny: an operation is allowed only if a rule below explicitly allows it. A denial raises
PolicyViolation naming the rule.
- Network: GET only; HTTPS only; port 443 (or none given); host exactly
  boards-api.greenhouse.io or careers.datadoghq.com after URL parsing, never by substring
  or prefix. Every other host is denied, including boards.greenhouse.io, jobs.lever.co
  and api.lever.co (PLAN §1). SecurityPolicy also refuses to start if the allow-list in
  config/run.json differs from ALLOWED_HOSTS, so neither can widen network access alone.
- Files: every path is resolved to a real absolute path against the project root,
  following .. and symlinks, before it is checked. Containment is decided by path
  components (Path.is_relative_to), never by string prefix.
  Read: config/, data/, memory/, notes/, runs/. Write: memory/, notes/, runs/. Write to
  config/ only with approve_config_write. Anything else is denied, even with approval.
  An existing runs/<run_id>/trace.jsonl is only ever appended to by the run that created it.

Not enforced here: redirects are refused in fetch.py (allow_redirects=False).
Credentials: no auth header is ever built, and fetch.py passes _no_auth so requests does
not read ~/.netrc. Proxy environment variables are not handled by this module.
"""

import json
import os
from pathlib import Path
from urllib.parse import urlsplit

from . import config as cfg

# PLAN §1 allow-list (O10): exactly these two hosts, GET only, no credentials.
ALLOWED_HOSTS = frozenset({"boards-api.greenhouse.io", "careers.datadoghq.com"})
ALLOWED_METHODS = frozenset({"GET"})
ALLOWED_PORTS = frozenset({None, 443})
READ_FOLDERS = ("config", "data", "memory", "notes", "runs")
WRITE_FOLDERS = ("memory", "notes", "runs")
APPROVAL_WRITE_FOLDER = "config"
CONFIG_FOLDER = "config"
RUNS_FOLDER = "runs"
TRACE_FILE_NAME = "trace.jsonl"
RUN_CONFIG = "config/run.json"


def allow_list_from_config(path: Path) -> frozenset:
    """The hosts config/run.json allows, after checking it says GET only and no credentials."""
    entries = json.loads(Path(path).read_text(encoding="utf-8"))["allow_list"]
    for e in entries:
        if e.get("methods") != ["GET"] or e.get("credentials") is not False:
            raise PolicyViolation(f"allow-list entry {e!r} must be GET only with credentials false",
                                  "config.allow-list-not-get-only")
    return frozenset(e["host"] for e in entries)


class PolicyViolation(Exception):
    """A validator refused an operation. `rule` names the rule that denied it."""

    def __init__(self, message: str, rule: str = "unspecified"):
        super().__init__(f"[{rule}] {message}")
        self.rule = rule


class SecurityPolicy:
    def __init__(self, root: Path | None = None, *, approve_config_write: bool = False):
        self.root = Path(root if root is not None else cfg.PROJECT_ROOT).resolve()
        self.approve_config_write = approve_config_write
        self._created: set[Path] = set()  # files this run's policy allowed to be created
        configured = allow_list_from_config(self.root / RUN_CONFIG)
        if configured != ALLOWED_HOSTS:
            raise PolicyViolation(f"config/run.json allow-list {sorted(configured)} differs from the "
                                  f"PLAN §1 allow-list {sorted(ALLOWED_HOSTS)}", "config.allow-list-mismatch")

    # --- helpers -------------------------------------------------------------
    def resolve(self, path) -> Path:
        """Real absolute path: relative paths against the project root; .. and symlinks followed."""
        p = Path(path)
        if not p.is_absolute():
            p = self.root / p
        return p.resolve()

    def _inside(self, resolved: Path, folder: str) -> bool:
        # The folder itself is not resolved, so a symlinked folder cannot widen the boundary.
        base = self.root / folder
        return resolved == base or resolved.is_relative_to(base)

    # --- network -------------------------------------------------------------
    def validate_network_request(self, method: str, url: str) -> None:
        if method not in ALLOWED_METHODS:
            raise PolicyViolation(f"method {method!r} is not allowed; only GET", "net.method-not-get")
        try:
            parts = urlsplit(url)
            host, port = parts.hostname, parts.port
        except (ValueError, TypeError, AttributeError) as e:
            raise PolicyViolation(f"cannot parse URL {url!r}: {e}", "net.unparseable-url") from e
        if parts.scheme != "https":
            raise PolicyViolation(f"scheme {parts.scheme!r} is not allowed; only https", "net.scheme-not-https")
        if host not in ALLOWED_HOSTS:
            raise PolicyViolation(f"host {host!r} is not on the allow-list", "net.host-not-allowed")
        if port not in ALLOWED_PORTS:
            raise PolicyViolation(f"port {port} is not allowed; only 443", "net.port-not-443")

    # --- files ---------------------------------------------------------------
    def validate_file_read(self, path) -> None:
        resolved = self.resolve(path)
        if any(self._inside(resolved, folder) for folder in READ_FOLDERS):
            return
        raise PolicyViolation(f"read of {resolved} is outside {', '.join(f + '/' for f in READ_FOLDERS)}",
                              "file.read-outside-allowed-folders")

    def validate_config_path(self, path) -> None:
        """The run config must resolve to a file inside config/ (JS2 GATE.md 9.10)."""
        resolved = self.resolve(path)
        if resolved == self.root / CONFIG_FOLDER or not self._inside(resolved, CONFIG_FOLDER):
            raise PolicyViolation(f"config {resolved} is not inside config/", "file.config-path-outside-config")
        self.validate_file_read(path)

    def validate_file_write(self, path) -> None:
        resolved = self.resolve(path)
        if self._inside(resolved, RUNS_FOLDER) and resolved.name == TRACE_FILE_NAME:
            existing_file = resolved.exists() and not resolved.is_dir()
            if existing_file and resolved not in self._created:
                raise PolicyViolation(f"{resolved} already exists; another run's trace is never written",
                                      "file.trace-overwrite")
            if not resolved.exists():
                self._created.add(resolved)
            return
        if any(self._inside(resolved, folder) for folder in WRITE_FOLDERS):
            return
        if self._inside(resolved, APPROVAL_WRITE_FOLDER):
            if self.approve_config_write:
                return
            raise PolicyViolation(f"write to {resolved} needs --approve-config-write",
                                  "file.config-write-needs-approval")
        raise PolicyViolation(f"write to {resolved} is outside {', '.join(f + '/' for f in WRITE_FOLDERS)} and config/",
                              "file.write-outside-allowed-folders")


class GuardedIO:
    """All network and file I/O made by the agent. Each method asks the policy first."""

    def __init__(self, policy: SecurityPolicy):
        self.policy = policy

    # --- network -------------------------------------------------------------
    def send(self, transport, method: str, url: str, timeout: float, on_authorized=None):
        self.policy.validate_network_request(method, url)
        if on_authorized is not None:
            on_authorized()  # e.g. count the request, only once it is allowed
        return transport.get(url, timeout)

    # --- reads ---------------------------------------------------------------
    def exists(self, path: Path) -> bool:
        self.policy.validate_file_read(path)
        return Path(path).exists()

    def read_bytes(self, path: Path) -> bytes:
        self.policy.validate_file_read(path)
        return Path(path).read_bytes()

    def read_config(self, path: Path) -> bytes:
        self.policy.validate_config_path(path)
        return Path(path).read_bytes()

    # --- writes --------------------------------------------------------------
    def make_dirs(self, path: Path) -> None:
        # Ask about every directory that would be created, not just the last one.
        path = Path(path)
        missing = [p for p in (path, *path.parents) if not p.exists()]
        for p in reversed(missing):
            self.policy.validate_file_write(p)
            p.mkdir(exist_ok=True)

    def create_new(self, path: Path, data: bytes) -> None:
        """Create a file that must not exist yet. Never overwrites (FileExistsError)."""
        self.policy.validate_file_write(path)
        with open(path, "xb") as f:
            f.write(data)

    def append_text(self, path: Path, text: str) -> None:
        self.policy.validate_file_write(path)
        with open(path, "a", encoding="utf-8") as f:
            f.write(text)

    def replace_atomic(self, path: Path, data: bytes) -> None:
        """Replace a file in one step (temp file + os.replace). Used for state and checkpoint."""
        path = Path(path)
        tmp = path.with_name(f".{path.name}.tmp-{os.getpid()}")
        self.policy.validate_file_write(tmp)
        self.policy.validate_file_write(path)
        with open(tmp, "xb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
