# 03 Action surface map

Every action the code can take, and every action it cannot, with what stops it.

| Action | Can it? | Enforced by |
|---|---|---|
| GET the datadog listing from boards-api.greenhouse.io | yes, 1 per live run | [src/policy.py](../src/policy.py) allow-list and [config/run.json](../config/run.json) budget, called from [scripts/live_run.py](../scripts/live_run.py) |
| GET a posting page on careers.datadoghq.com | yes, at most 10 per live run and 4 per controlled failure | [src/fetch_url.py](../src/fetch_url.py) (allow-list checked on every redirect hop) behind [src/policy.py](../src/policy.py); caps in [scripts/live_run.py](../scripts/live_run.py) and [scripts/controlled_failure.py](../scripts/controlled_failure.py) |
| Write files under `runs/` | yes, new files only | `atomic_write` in [src/proposal.py](../src/proposal.py) refuses an existing file; the scripts refuse when their record exists |
| Append to `runs/approvals.jsonl` | only [scripts/approve.py](../scripts/approve.py), run by a person | not enforced in code that nothing else writes it; [src/gate.py](../src/gate.py) only reads it, and [tests/test_gate.py](../tests/test_gate.py) checks the gate never creates or changes it |
| POST anything (apply, submit a form) | no | [src/policy.py](../src/policy.py): GET only |
| Send to any other host | no | [src/policy.py](../src/policy.py) allow-list, for every request made through it |
| Log in or send credentials | no | [src/fetch.py](../src/fetch.py) sends no auth and stops `~/.netrc` lookup; config/run.json says credentials false |
| Email, message, or send a draft | no | not enforced in code, by design absent (no mail or messaging code exists) |
| Approve a proposal | no | [src/gate.py](../src/gate.py) can only read approvals; APPROVED needs a record from scripts/approve.py |
