# src/ (and rubric_B.md, config/): files copied from JS4

Copied 2026-12-13 by Claude Code (prompts/02_gate.md), from the working tree of
`../js4-plan-evidence-memory`. Source commit: `7364691` (the last JS4 commit). No git command
was run in this step, so "working tree == 7364691" was not re-checked with `git show`; the
session's starting `git status` showed no modified tracked files, only untracked JS3
transcripts. Each file's sha256 is listed so the copy can be checked later
(`git show 7364691:fall-2026/meena-p/js4-plan-evidence-memory/<source path> | shasum -a 256`).

Every file below is a byte-identical copy (the sha256 of the copy equals the sha256 of the
source at copy time). JS5 reads only these copies; nothing in JS5 reads `../js4-plan-evidence-memory`
at run time.

| File in JS5 | Source path (in `../js4-plan-evidence-memory`) | Source commit | sha256 | Changed? |
|---|---|---|---|---|
| `src/__init__.py` | `src/__init__.py` | `7364691` | `605cf6525d544b5968775294bd74c8af0b01801c3bf13d13cd314c3ac20ec6b2` | no |
| `src/config.py` | `src/config.py` | `7364691` | `663bed800c5aa87b64a8bc2c189601e981bae0e14a1c21f03abf1946572f1956` | no |
| `src/memory.py` | `src/memory.py` | `7364691` | `1a07cbb20f7e235a0d9f04c9e472db81b873343240fb4be15b54f00b0dd5d9a5` | no |
| `src/store.py` | `src/store.py` | `7364691` | `d86f7625fefa9b49dc3d460b69123c0b22412e4c119b9c99c14ed131bd13f561` | no |
| `src/checks.py` | `src/checks.py` | `7364691` | `f166cdf79440da08529ef94f01d4a817a0fc4f8e2f5e53acdbbcc24456fa814f` | no |
| `src/fetch.py` | `src/fetch.py` | `7364691` | `e4cc6ea7979707dfa35a1729ae69e048fa8ee57964429875c9f189617ebed32e` | no |
| `src/fetch_url.py` | `src/fetch_url.py` | `7364691` | `b98fc606295581e8ca5887dea5f647bd1dc6361b6f16ae63bc7e49f9863e6b96` | no |
| `src/policy.py` | `src/policy.py` | `7364691` | `8acd492de6c183ed439ce8540d3d8c9a760308feae92b0a61349eb8a9793e915` | no |
| `src/postings.py` | `src/postings.py` | `7364691` | `538417910d7024ba27db07726d92ca588c308a3a5911c5a92deb16eee1759f32` | no |
| `src/location.py` | `src/location.py` | `7364691` | `a02837981ed6528b6e2f0e5e94dc7f9c627d4a2e1144f978a904f36ea1f90fe6` | no |
| `src/filter_v3.py` | `src/filter_v3.py` | `7364691` | `d7749b134616bee6a5eeed84bedd09f08af33e63a250086097023cb4a4ebee3c` | no |
| `src/FILTER.md` | `src/FILTER.md` | `7364691` | `f526811d11e02a86d286c9808bb75b8bf3f38cadbd78dd331ca51c182cfb6000` | no (equals the pinned FILTER.md sha that Watcher A requires) |
| `src/watcher_a.py` | `src/watcher_a.py` | `7364691` | `1808c7cab9eae3ad5b82fea6f163a67e07cfa9c265b2748d9f311f938cc58343` | no |
| `src/watcher_b.py` | `src/watcher_b.py` | `7364691` | `b69e714f283c7e329fadb79e050bc9d0bd5e9d4b12e7869afe4ab9917b657747` | no |
| `src/runconfig.py` | `src/runconfig.py` | `7364691` | `9675ecf19fb0557ae5497fc2de42511a98484ea9998f84503397687e99d79974` | no |
| `rubric_B.md` | `rubric_B.md` | `7364691` | `0c774421d94aff0f3717e14738bddc5d54ba285609f753546c21fbbb995e23eb` | no (Watcher B reads it from the folder root) |
| `config/run.json` | `config/run.json` | `7364691` | `2e77f3dac3e370ed643b0a08c9e021d4c4c66875a88b9e41e88f80ee372f5cd5` (as copied) | yes, 2026-12-13: `max_requests_per_board` 10 -> 15 (see below) |
| `config/markers_v1.json` | `config/markers_v1.json` | `7364691` | `50971c2b4e42079bc03597fa61340e2b0f49e6fa0ee0f84f41edf0eabf66785d` | no |

Why these files (the dependency closure of what the prompt named):
- named in the prompt: `store`, `checks`, `fetch`, `fetch_url`, `policy`, `postings`, `location`,
  `filter_v3`, `FILTER.md`, `watcher_a`, `watcher_b`, `runconfig`, `rubric_B.md`, `config/`.
- added as dependencies: `config.py` (imported by `postings`, `filter_v3`, `policy`),
  `memory.py` (imported by `checks` for `derive_status`), `__init__.py` (package marker).
- not copied: JS4 `filter.py` (v1 filter, unused by Watcher A), `day1.py`, `notes.py`,
  `contention.py` (JS4 day-1 seeding and notes contention; JS5 does not use them).

The JS4 module docstrings still say "JS4" and cite JS4 PLAN/REVIEW items; they were left
unchanged so the copies stay byte-identical.

New in JS5 (not copied): `src/proposal.py`, `src/fingerprint.py`, `src/gate.py`.

Data seeded from JS4 for offline work: see `data/js4_day2/SOURCE.json` (label `seeded_from_js4`).

## 2026-12-13: `config/run.json` changed (prompts/03_fixes.md item 4)

`config/run.json` is no longer byte-identical to JS4 `7364691`. One value changed:
`max_requests_per_board` 10 -> 15. Every other key is unchanged (`max_total_requests` stays 20,
which is at least 15; the allow-list is unchanged, so `src/policy.py` still starts).

Arithmetic, the most one JS5 night can send to the one board:
- 1 listing GET (boards-api.greenhouse.io);
- up to 10 URL checks for one batch (APPROVAL.md section 6: the attention budget is 10 postings);
- up to 4 URL checks for the controlled-failure trigger (`scripts/controlled_failure.py`: at most
  2 gone ids + 2 controls, capped at `MAX_IDS = 4` requests, redirect hops included);
- 1 + 10 + 4 = 15.

sha256 of `config/run.json` after the change: `fb2c04221386fac0de68f6c7ba4af6c3231d1bec49fb24925f3048a2d05163e3`.
