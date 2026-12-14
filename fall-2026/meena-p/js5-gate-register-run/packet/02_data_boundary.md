# 02 Data boundary

What the agent may read and send, and what stays out: two hosts, GET only, no credentials, no personal
data of a real person.

- [REGISTER.md](../REGISTER.md) (written by Meena): the register of data the agent touches.
- [config/run.json](../config/run.json): the allow-list (boards-api.greenhouse.io and careers.datadoghq.com, GET only, credentials false) and the request budget (15 per board).
- [src/policy.py](../src/policy.py): the code that refuses any request that is not GET, HTTPS, port 443 and an allow-listed host, and refuses to start if the allow-list in config/run.json differs.
- [notes/terms_check_2026-12-13.md](../notes/terms_check_2026-12-13.md): Meena's robots and terms check before the live run.
