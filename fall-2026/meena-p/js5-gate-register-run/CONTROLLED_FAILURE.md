# CONTROLLED_FAILURE.md (prediction written 2026-12-13, before the run)

## Prediction
Failure I expect: a posting that has closed since the data was fetched rides into an approved shortlist, because the proposal is built from listing and memory data that do not look at the posting page.

Independent check that should catch it: a fresh GET of every shortlisted posting's page on careers.datadoghq.com, made after the listing fetch and before the approval counts. It fails differently from what produced the proposal: the proposal comes from the Greenhouse listing and JS4 memory, while the check asks Datadog's own careers host. In JS4 this signal was real: all 6 sampled gone ids returned 404.

How I will trigger it on purpose: build a proposal from JS4's Dec 6 memory, which is a week old, so that it includes at least one id that is gone tonight, and ask the gate to approve it.

What I expect to see: the URL check marks that posting closed, and the gate refuses to let the approval count (DEFERRED or REFUSED, never APPROVED), with the posting id and the 404 recorded.

Recovery, with my review: rebuild the proposal without the closed posting, which gives a new fingerprint; I read the new batch and approve it myself; both fingerprints and both gate outcomes are recorded.

What would prove me wrong: the gate returns APPROVED for a proposal that contains a posting whose page returns 404 or redirects away.

## Result
Filled in after the run, from runs/F_controlled_failure.txt.

## Note added before the run (2026-12-13, before scripts/controlled_failure.py --live was run)

The trigger as built (scripts/controlled_failure.py, prompts/03_fixes.md) differs from "How I will trigger it on purpose" above in two ways:
1. The trigger proposal is bound to tonight's listing fetch time, not Dec 6. At its Dec 6 time the gate defers it as STALE_DATA first (runs/A_stale_proposal_gate.txt), so the URL check would never be the check that caught the closed posting.
2. It does not pass through the watchers, because Watcher A kept 0 of 392 real postings on Dec 6 (runs/E_eval_split.txt), so a filtered trigger would be empty. It is labelled SEEDED and is never approved (APPROVAL.md AM4).

The prediction is unchanged: the gate must give REFUSED URL_CLOSED (never APPROVED) for a trigger batch containing a posting whose page now returns 404 or redirects away, and the record must say the URL check produced that reason.

In my words, why this change keeps the test honest: I made this change to isolate the URL check and verify that it independently detects a closed posting, rather than allowing the stale-data check or the watchers to prevent the intended failure from reaching the gate. By explicitly labelling the batch as SEEDED and making it ineligible for approval, I can test the failure without weakening the rules governing a genuine proposal.

## Result (filled in after the run, 2026-12-13, from runs/F_controlled_failure.txt)

Triggered: yes, live. Tonight's listing was run 20261214T005759Z (runs/L_20261214T005759Z/LIVE_RUN.txt), fetched 2026-12-14T00:57:59Z (19:57 ET on Dec 13). The SEEDED trigger held 4 ids from JS4 memory v2: 7452669 and 7515110 (listed on Dec 6, gone from tonight's listing) and controls 1497543 and 1694375 (still listed).

Observed: the URL check (a fresh GET of each posting page, 4 requests to careers.datadoghq.com) returned 404 for 7452669 and 7515110 and 200 for both controls. The gate said REFUSED URL_CLOSED, produced by the URL check, not STALE_DATA. Trigger fingerprint 2b35f07aa625ad8e72f6990d42880fa86d0644914f6a011e82a2097a2b599a36, recovery fingerprint 97d2851b202bc6e3b2c119a0f10245c1b1d037ea0195e9470b1c5a8f77fef62c; they differ.

Prediction: held. The gate did not return APPROVED for a batch containing a posting whose page returns 404.

Recovery, with my review: The rebuilt batch without the closed ids (runs/F_controlled_failure/SEEDED_recovery_batch.json) was refused NO_APPROVAL because no one approved it. I reviewed it and my decision is: WITHHOLD APPROVAL. Although removing the two closed postings resolved the specific URL failure and produced a new fingerprint, the remaining postings were deliberately seeded for testing and did not pass through the watchers. I therefore cannot establish that they are suitable for Jordan Lee.

This differs from my committed prediction ("I read the new batch and approve it myself") because: I initially expected to approve the recovered batch after removing the closed postings. However, the amended experimental design explicitly separates SEEDED test batches from genuine proposals. Approving the recovery would violate APPROVAL.md AM4 and confuse successful failure recovery with actual job suitability. I chose to preserve the approval boundary rather than force the outcome to match my original prediction.

What this does not show: This experiment does not demonstrate that the agent can identify suitable jobs, detect every type of closed posting, or reliably determine work-authorization eligibility. An HTTP 200 response alone does not establish that a job is suitable or accepting applications. The experiment demonstrates only that the independent URL check detected the two observed closed postings, the gate refused the trigger batch, and removing those postings produced a different fingerprint without granting automatic approval.
