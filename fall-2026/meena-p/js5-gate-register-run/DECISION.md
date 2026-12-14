# DECISION.md: would I rely on this agent for my own search tomorrow?

Written by Meena Periasamy, 2026-12-13.

## The evidence (each line cites its record)

- Tonight: 405 Datadog postings listed, 0 proposed; the gate said REFUSED EMPTY_PROPOSAL (runs/L_20261214T005759Z/LIVE_RUN.txt).
- Watcher A rejected 405 of 405; Watcher B alone would have kept 211 (52%) (same file).
- Eval: 3 of 7 adversarial constructed cases got through to a proposal: constructed-auth-3 (unknown work-authorization wording read as no restriction), constructed-fool-3 (London, with "US" in the location text), constructed-keyword-1 (event coordinator matching the title rule) (runs/E_eval_split.txt).
- The URL check caught both closed postings in the controlled failure (runs/F_controlled_failure.txt).
- An approval was bound to its fingerprint: APPROVED, then REFUSED after one field changed (runs/G_fingerprint_change_CONSTRUCTED.txt, CONSTRUCTED).
- The "newer run" expiry in APPROVAL.md section 1 does not see live runs (prompts/04_live_tools.md report). Not fixed.

## Decision: NARROW

I would use this agent tomorrow only as a supervised research and verification tool, not as an independent decision-maker for my job search. I would limit its responsibilities to retrieving public job listings, organizing posting information, and checking whether individual posting pages remain accessible. I would not rely on its current filtering logic to determine which opportunities deserve my attention, nor would I authorize applications or external communication.

## Reasons

First, a 100% skip rate does not necessarily indicate a successful filtering system. Watcher A rejected all 405 live postings, while Watcher B would have retained 211. This disagreement makes me question whether the filtering criteria are excessively restrictive. However, I cannot conclude that Watcher A incorrectly rejected suitable jobs without independently reviewing those postings.

Second, three of seven constructed adversarial cases reached the proposal stage. These failures concern location, work authorization, and actual job responsibilities, all of which are important to my own job search. As an international student seeking employment in the United States, I cannot afford to treat an automated interpretation of work-authorization wording as a reliable eligibility decision.

Third, the controlled failure and fingerprint demonstration give me evidence that specific safeguards work under the tested conditions. The URL check detected both closed postings, and changing a bound field invalidated my approval in the constructed demonstration. These results justify retaining those safeguards, but they do not establish the reliability of the entire agent.

Finally, the unresolved newer-run expiry limitation means that the implementation does not fully enforce the approval contract I originally defined. I would not rely on its approval mechanism operationally until this gap is corrected and independently tested.

My decision is therefore to narrow the agent's responsibilities rather than abandon the project or claim that it is ready for unrestricted use. I would expand its scope only after addressing the known failures, evaluating both incorrect inclusions and incorrect exclusions, and verifying that the implementation satisfies the approval contract.

## Transfer

One task I will hand to an agent more readily after this work: Collecting and organizing public job-posting information and performing bounded, read-only URL checks. These are repetitive tasks with observable outputs that I can independently verify against source records.

One task I will keep practising myself: Evaluating whether a job genuinely matches my qualifications, career goals, and work-authorization circumstances. I want to strengthen my ability to distinguish meaningful job responsibilities from superficial keyword matches, recognize ambiguous eligibility requirements, and make evidence-based decisions rather than accepting an agent's recommendation without questioning it.