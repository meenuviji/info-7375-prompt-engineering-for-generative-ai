# PREMORTEM (written 2026-12-06, before any memory code exists)

**Prediction:** My design will **not** detect a silent state rollback if an earlier copy of `memory/seen_postings.json` or `notes/notes.json` is restored directly on disk (for example via file copy, `git checkout`, or editor undo), reverting the stored version number to `N` and allowing subsequent compare-and-swap writes to advance from `N` while silently dropping newer state/notes entries.

**Why my design is exposed:** Compare-and-swap version checking validates `expected_version` against the current file's `version` field at write time, but it does not record an append-only history digest, prior state hash chain, or run-ID monotonic check across external file replacements.

**How I will trigger it on purpose:** Advance `memory/seen_postings.json` (and/or `notes/notes.json`) through a normal commit to version `N+1` with a distinct record, overwrite the file on disk with a saved snapshot from version `N`, and run a follow-up write expecting version `N` to see whether it succeeds and drops the `N+1` record.

**What I expect my design to do:** I expect the version check to accept the write against restored version `N` and advance to `N+1` without raising a rollback error, leaving the missing earlier `N+1` record as the concrete evidence in the state/notes diff.

**What would prove me wrong:** The store detects that the restored state lacks expected prior entries/lineage (or refuses a write when a monotonic run/history ledger shows version `N+1` already existed) even after a direct file-level restore to version `N`.
