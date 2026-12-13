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
