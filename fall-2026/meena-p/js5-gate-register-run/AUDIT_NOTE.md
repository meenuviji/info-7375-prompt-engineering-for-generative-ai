# AUDIT_NOTE.md (Meena Periasamy)

## 1. My predictions, written 2026-12-13 before the review

What I predict the reviewer will find (3 to 5):

1. I think the reviewer will question why Watcher A rejected all 405 postings in the live run. Even though I met the skip-rate requirement, I have not shown that the agent can find suitable jobs without rejecting too many.

2. I expect the reviewer to point out the three constructed cases that passed the filters incorrectly. The work-authorization, location, and keyword-matching rules still have limitations that could affect a real job search.

3. I think the reviewer will find that the newer-run expiry condition in APPROVAL.md is not fully implemented. This means the gate does not enforce everything I originally specified in my approval document.

4. I expect the reviewer to question whether recording my name in the approval file is enough to establish that I personally approved the proposal. The current implementation does not authenticate my identity.

5. I think the reviewer will question how much the controlled failure and fingerprint demonstration actually prove. The URL check worked for the selected postings, but the successful approval was on a constructed posting, not a real job.

## 2. The review

(Added after the review.)

## 3. My judgment of each finding: genuine or false positive

(Added after the review.)

## 4. Gap Account: what a reviewer of this kind could never reach

(Added after the review.)