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

## Amendments

Appended: 2026-12-13, after the gate code, before the live run.

These record rules that src/gate.py and src/fingerprint.py already enforce but the sections above did not state. The sections above are unchanged.

Code: commit cba7243 (gate, fingerprint) and the fix-pass commit (prompts/03_fixes.md).

Facts listed in notes/03_fixes_facts.md.

These amendments are explicit additions to the approval contract, not retroactive claims that the original specification anticipated every implementation detail. Their purpose is to reconcile the written governance rules with the implemented behavior before the live run.

### AM1: Section 3, what the fingerprint covers

The fingerprint covers the scope, each posting's bound fields (id, title, location, absolute_url, pay_span_text, sponsorship_result, listing_sha256), and also batch_index and batch_count.

A saved batch relabelled from batch 4 to batch 1 is refused as FINGERPRINT_MISMATCH (tests/test_gate.py:252).

**Why I accept this:**

I accept this amendment because my approval is not only an approval of the posting content but also an approval of that content within a particular review batch. The batch index and batch count are part of the review context and determine whether the proposal falls within my attention budget.

Without binding these fields to the fingerprint, an unchanged collection of postings could be relabelled as an earlier batch and potentially bypass the limit of three batches per session. This would undermine the attention-budget rule even though the posting content itself had not changed.

Including the batch metadata makes the approval specific to both the content and its position within the review process. A change to either requires a new fingerprint and a new human decision.

I consider this a necessary strengthening of the original approval contract because the agent must not be able to reuse an approval in a different review context.

### AM2: Sections 2 and 4, URL-check outcomes

A batch with a posting whose page check says closed is REFUSED URL_CLOSED.

A posting with no URL check, or a check made before the listing fetch, is DEFERRED (URL_NOT_CHECKED, URL_CHECK_BEFORE_LISTING).

The 24-hour STALE_DATA check runs before these, so old data is deferred before any URL result is read.

**Why I accept this:**

I accept this amendment because a confirmed closed posting, a missing URL check, and an outdated URL check represent different evidence states and should not produce the same decision.

A confirmed closed posting provides evidence that the proposal fails its availability requirement. Refusal is therefore appropriate.

A missing URL check does not establish that the posting is closed, but it also does not establish that the posting is open. Deferral is appropriate because the missing evidence can potentially be obtained through another permitted check.

A URL check performed before the listing fetch does not validate the posting as represented in the current proposal. Requiring the check to occur after the listing fetch ensures that the availability evidence belongs to the current evaluation sequence.

I also accept checking data freshness before interpreting URL outcomes. An old result should not be presented as evidence of current availability or closure. Deferring stale data first prevents the gate from making a current decision using expired observations.

This amendment preserves the distinction between negative evidence and insufficient evidence. It also prevents the agent from treating uncertainty as permission to approve.

### AM3: Section 4, an empty proposal

A proposal with no postings is REFUSED EMPTY_PROPOSAL, checked before the data age, whatever its age.

It replaces DEFERRED EMPTY_BATCH.

Recorded on the JS4 day-2 data in runs/A_stale_proposal_gate_03fixes.txt.

**Why I accept this:**

I accept this amendment because an approval must authorize a specific, meaningful proposal. An empty shortlist contains no postings for me to review and therefore provides no substantive object of approval.

Deferring an empty proposal because of stale data could incorrectly suggest that refreshing the existing proposal is sufficient to make it eligible for approval. The more fundamental issue is that the proposal contains nothing to approve.

Checking for an empty proposal before checking data freshness makes the refusal reason more precise. It also prevents an empty batch from being treated as an acceptable outcome merely because other conditions, such as the approver identity or fingerprint, happen to be valid.

This does not mean that a search returning zero eligible postings is a system failure. Zero eligible postings can be a legitimate and useful search result. The distinction is that a valid search result is not necessarily a valid approval request.

I accept the possibility that the agent produces no shortlist rather than lowering its filtering standards to manufacture something for human approval.

### AM4: Section 1, the controlled-failure trigger is not a proposal

scripts/controlled_failure.py builds a SEEDED batch from JS4 memory v2 ids (at most 2 gone tonight, 2 still listed), bound to tonight's listing fetch time, without passing through the watchers, and skipping ids whose text would make the gate escalate.

It exists only to test the URL check. It is never approved.

**Why I accept this:**

I accept this amendment because the purpose of a controlled failure is to deliberately expose a weakness or failure condition under observable circumstances, rather than wait for the normal pipeline to encounter it accidentally.

If the seeded postings were required to pass through both watchers before reaching the URL-check stage, the earlier filtering stages could remove the intended failure cases. This would prevent the experiment from directly exercising the independent availability check.

The SEEDED batch is therefore a deliberately constructed test input, not a legitimate shortlist. Bypassing the watchers is acceptable only within this explicitly bounded experiment. It is not acceptable as part of the normal proposal-generation process.

Skipping postings that would trigger escalation isolates the intended failure condition and reduces the possibility that a different gate outcome prevents the URL check from being exercised.

Binding the test batch to tonight's listing fetch time establishes the temporal context of the experiment. It does not establish that every seeded posting appeared in tonight's listing or satisfied the normal eligibility rules.

I accept this separation because it allows the URL-check mechanism to be tested without weakening the requirements for a genuine proposal. The seeded batch must remain distinguishable from production proposals, and it must never receive human approval.

The controlled-failure record must separately identify the seeded inputs, the expected failure, the observed gate response, and the reviewed recovery. Until those observations exist, this amendment describes the experiment's design rather than proving that the check works.

A successful controlled-failure experiment would demonstrate only the behavior exercised by that experiment. It would not establish that the complete agent is reliable, that every shortlisted posting is live, or that the agent is ready for unsupervised use.
