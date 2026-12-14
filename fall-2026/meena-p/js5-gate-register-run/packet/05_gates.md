# 05 Gates

Every verdict the gate gave in a recorded run, with its record and the kind of input.

| Verdict and reason | Input | Record |
|---|---|---|
| REFUSED EMPTY_PROPOSAL | live listing, 2026-12-14 (0 proposed) | [runs/L_20261214T005759Z/LIVE_RUN.txt](../runs/L_20261214T005759Z/LIVE_RUN.txt) |
| REFUSED URL_CLOSED | SEEDED trigger batch, live URL checks (2 ids 404) | [runs/F_controlled_failure.txt](../runs/F_controlled_failure.txt) |
| REFUSED NO_APPROVAL | SEEDED recovery batch (closed ids removed) | [runs/F_controlled_failure.txt](../runs/F_controlled_failure.txt) |
| APPROVED APPROVAL_VALID | CONSTRUCTED batch with Meena's approval | [runs/G_fingerprint_change_CONSTRUCTED.txt](../runs/G_fingerprint_change_CONSTRUCTED.txt) |
| REFUSED FINGERPRINT_MISMATCH | the same CONSTRUCTED batch with one bound field changed | [runs/G_fingerprint_change_CONSTRUCTED.txt](../runs/G_fingerprint_change_CONSTRUCTED.txt) |
| DEFERRED STALE_DATA | SEEDED JS4 Dec 6 data, more than 24 h old | [runs/A_stale_proposal_gate.txt](../runs/A_stale_proposal_gate.txt) |
| ESCALATED SECURITY_CLEARANCE | CONSTRUCTED posting mentioning a clearance | [runs/H_escalation_CONSTRUCTED.txt](../runs/H_escalation_CONSTRUCTED.txt) |

- [src/gate.py](../src/gate.py): the order of the checks and every reason code.
- [tests/test_gate.py](../tests/test_gate.py): the offline tests for each verdict.
