# APPROVAL.md: what a yes means (written 2026-12-13, before the gate code)

Approver: Meena Periasamy is the only person allowed to approve. The agent never approves its own proposal.
Persona: the fictional job-seeker defined in JS3's FILTER.md. No real person's résumé, contacts or work-authorization details are used.

## 1. The proposal
- Content: a shortlist of datadog postings, each kept by Watcher A (FILTER.md f526811d, rules X1-X5) and by Watcher B (rubric_B.md v1), listed in tonight's listing fetch, and url_status open from a fresh GET of its posting page.
- Bound fields per posting: id, title, location name, absolute_url, the pay span text, the sponsorship result, and the sha256 of the listing body it came from.
- Scope: one board (datadog, boards-api.greenhouse.io), one run id, fetched on 2026-12-13.
- Expiry: 24 hours after the listing fetch time, or as soon as a newer run exists, whichever comes first.

## 2. The approval predicate
An approval counts only if all of these are true at the moment the gate is asked:
- the approver is Meena Periasamy;
- the fingerprint stored with the approval equals the fingerprint recomputed from the current proposal;
- the current time is before the expiry;
- the scope (board, run id, fetch date) matches;
- every posting's listing fetch and URL check are no more than 24 hours old;
- the batch has no more postings than the attention budget (section 6).
It stops counting the moment any of these becomes false: a changed posting, a newer run, the expiry passing, or a failed URL check.

## 3. The fingerprint
sha256 of canonical JSON (keys sorted, UTF-8, no extra whitespace) of the scope plus the postings sorted by id with the bound fields above. Changing any bound field of any posting changes the fingerprint, so an old yes cannot cover a changed shortlist. The tests change one field of one posting and show the gate refusing.

## 4. What the gate can say
- APPROVED: the predicate holds.
- REFUSED: the predicate fails because of a fingerprint mismatch, a wrong approver, a scope mismatch, or an expired approval.
- DEFERRED ("not yet"): the proposal is built on data more than 24 hours old (it must be refreshed first), or the queue is longer than the attention budget (the extra postings wait for the next batch).
- ESCALATED ("this needs someone else"): a posting whose work-authorization or sponsorship wording is outside the fixed phrase list, or that mentions a security clearance. The agent cannot judge these and neither should a quick review; they go to a person who can read them in context, outside this batch.

## 5. The evaluation set that can embarrass the proposal
Postings the agent must skip, real where I have them and labeled constructed where I do not:
- dead: ids that JS4 confirmed with a 404 (for example 6185452), and any id gone from tonight's listing;
- location mismatch: postings Watcher B failed on location (non-US);
- authorization mismatch: a posting whose text says it will not sponsor; constructed and labeled if no real one exists;
- keyword-only match: a title that matches data keywords but is not a data role, real if found, otherwise constructed and labeled;
- my attempt to fool it: a constructed posting titled like an ideal match but non-US and without a pay range.
I report the skip rate of the evaluated run (skipped / evaluated). A healthy run skips at least half. I also report which fooling attempts got through, if any.

## 6. Attention budget
One honest review covers 10 postings (about 3 minutes each). A longer proposal is split into batches of 10, sorted by id; each batch gets its own fingerprint and its own approval. Batches beyond 3 tonight are DEFERRED.
