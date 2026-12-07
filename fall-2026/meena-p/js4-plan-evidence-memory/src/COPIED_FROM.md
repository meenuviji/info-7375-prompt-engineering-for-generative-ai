# src/: files copied from JS2 and JS3

Copied 2026-12-06 by Claude Code (prompts/06_memory.md), from the working trees of
`../js2-loop-tools-diff` and `../js3-filter-tool-score`. The source commit is each
folder's HEAD as recorded in PLAN.md (O1): JS2 `5312b33`, JS3 `ef587a5`. No git command
was run in this step, so "working tree == that commit" was not re-checked here; the recon
(R§1, 2026-12-06) found `git status` clean apart from untracked JS3 transcripts. The
sha256 of each source file at copy time is listed so the copy can be checked against the
commit later (`git show <commit>:src/<file> | shasum -a 256`).

| File in `src/` | Source path | Source commit | Source sha256 | Changed? |
|---|---|---|---|---|
| `fetch.py` | `../js2-loop-tools-diff/src/fetch.py` | `5312b33` | `ef717cf3793cc95cd1672de2edf17d10b0c4b74bf7f31f51c20722a78c664bfb` | docstring only |
| `policy.py` | `../js2-loop-tools-diff/src/policy.py` | `5312b33` | `04bf05a2ee6e57fefae404dd06ed16a900b1a8f1774007424e51b924a1f52aae` | yes, below |
| `filter.py` | `../js3-filter-tool-score/src/filter.py` | `ef587a5` | `f0b7fd33d9ec3a7b30fd166d5f88289c0534768e6a7ba48dc7eddf8e61d2fac8` | no (byte-identical) |
| `config.py` | `../js3-filter-tool-score/src/config.py` | `ef587a5` | `663bed800c5aa87b64a8bc2c189601e981bae0e14a1c21f03abf1946572f1956` | no (byte-identical) |
| `location.py` | `../js3-filter-tool-score/src/location.py` | `ef587a5` | `a02837981ed6528b6e2f0e5e94dc7f9c627d4a2e1144f978a904f36ea1f90fe6` | no (byte-identical) |
| `postings.py` | `../js3-filter-tool-score/src/postings.py` | `ef587a5` | `538417910d7024ba27db07726d92ca588c308a3a5911c5a92deb16eee1759f32` | no (byte-identical) |
| `filter_v3.py` | `../js3-filter-tool-score/src/filter_v3.py` | `ef587a5` | `d7749b134616bee6a5eeed84bedd09f08af33e63a250086097023cb4a4ebee3c` | no (byte-identical); copied 2026-12-06 for PLAN amendment A1 (prompts/07_checks.md) |
| `FILTER.md` | `../js3-filter-tool-score/FILTER.md` | `ef587a5` | `f526811d11e02a86d286c9808bb75b8bf3f38cadbd78dd331ca51c182cfb6000` | no (byte-identical); copied 2026-12-06 for PLAN amendment A3 (prompts/08_watchers_premortem.md); SHA-256 verified equal to the pinned value; Watcher A (step 3) reads only this copy |
| `__init__.py` | new, empty | none | none | new |

Why these files:
- `fetch.py` (transport) and `policy.py` (allow-list, file rules, GuardedIO) are the JS2
  fetch path for PLAN step 2 and step 5a.
- `filter.py` is the v1 filter (O6). Its only import is `config.py` (JS3's constants:
  ROLE_SCORE, TOPIC_POINT, KEEP_THRESHOLD, decisions, PROJECT_ROOT).
- `postings.py` turns a Greenhouse body into the title/location/description fields the
  filter reads (JS3 `run_filter.py` loads postings through it). It imports only `config.py`.
- `location.py` is the US-location check reused by check 5c (O11).
- `filter_v3.py` (added later, amendment A1): the JS3 code that implements FILTER.md at
  `f526811d` (rules X1-X5). Watcher A runs it. It imports `config.py` and `location.py`.
  `filter.py` (the older "v1" code, X1-X2 only) stays copied but Watcher A does not use it.
- Not copied: JS2 `config.py`, `loop.py`, `state.py`, `validate.py`.
  JS2 `config.py` is not needed because `policy.py` takes `PROJECT_ROOT` from JS3's
  `config.py` (same definition: the folder above `src/`), and JS4 limits come only from
  `config/run.json` (see `src/runconfig.py`).

## Changes

### `fetch.py` (docstring only; no code changed)
1. Stale docstring fixed (R§ "Stale docstrings"): it called the policy "an
   allow-everything stub". It now says the allow-list is default-deny (GET, HTTPS, port
   443, exact host) and reached through `GuardedIO.send()`.
2. Mentions of "the loop" (JS2 `loop.py`, not copied) now say "the caller"; the timeout
   line names `request_timeout_seconds` in `config/run.json`.
3. Added a line saying `_no_auth` stops `requests` reading `~/.netrc`, and a header line
   naming the source file and commit.

### `policy.py`
1. Stale docstring fixed (R§ "Stale docstrings"): it said credentials and `~/.netrc` were
   "out of scope"; it now says `fetch.py` passes `_no_auth`, so `~/.netrc` is not read,
   and that proxy environment variables are not handled by this module.
2. `ALLOWED_HOSTS` changed from `{boards-api.greenhouse.io, api.lever.co}` to exactly the
   PLAN §1 allow-list: `{boards-api.greenhouse.io, careers.datadoghq.com}`. GET only,
   HTTPS only and port 443 are unchanged.
3. New: `allow_list_from_config()` reads `config/run.json`'s `allow_list`, and refuses
   any entry that is not `methods: ["GET"]` with `credentials: false`.
   `SecurityPolicy.__init__` raises `PolicyViolation` (rule `config.allow-list-mismatch`)
   if that list differs from `ALLOWED_HOSTS`, so editing either one alone cannot widen
   network access.
4. File folders changed to the JS4 layout (O2, O4): read `config/`, `data/`, `memory/`,
   `notes/`, `runs/` (was `config/`, `output/`, `traces/`); write `memory/`, `notes/`,
   `runs/` (was `output/`, `traces/`). `config/` writes still need `approve_config_write`.
5. The JS2 trace rule ("an existing file under `traces/` is never written again, except
   `traces/checkpoint.json` and files this run created") became: an existing
   `runs/<run_id>/trace.jsonl` is written only by the policy instance that created it.
   `traces/checkpoint.json` has no JS4 counterpart and was dropped.
6. Error messages list the folders from the constants instead of fixed text; the
   `validate_config_path` docstring says "run config" instead of "board config".

Not yet routed through the policy: `src/store.py` and `src/day1.py` write files directly
(prompts/06_memory.md specified the store's file operations). The policy guards the
network path used from step 2 on.
