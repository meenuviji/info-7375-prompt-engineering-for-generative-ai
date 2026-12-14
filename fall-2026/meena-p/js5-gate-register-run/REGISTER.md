# REGISTER.md: AI-use register for Job-Search Agent 5

Written by Meena Periasamy, 2026-12-13, after the live run (runs/L_20261214T005759Z/LIVE_RUN.txt).

## 1. Data

Labels follow the course policy: public, synthetic, or personal.

| Source or file | Label | Where it is stored | How long it is kept | How it is deleted |
|---|---|---|---|---|
| Greenhouse listing bodies: runs/L_20261214T005759Z/raw/, data/js4_day2/ (SEEDED from JS4) | public | this folder and the public GitHub repo | Until course grading and any applicable grade-review period are complete | Remove local files and tracked repository copies; review Git history for remaining copies |
| Datadog posting pages: runs/F_controlled_failure/*.body | public | this folder and GitHub | Until grading and any applicable grade-review period are complete | Delete local and tracked copies; review Git history for remaining copies |
| JS4 memory v2: data/js4_day2/v2.json (ids and statuses derived from public listings) | public (derived) | this folder and GitHub | Until grading and any applicable grade-review period are complete | Delete local and tracked copies, including reviewing copies retained in JS4 |
| The persona, Jordan Lee (src/FILTER.md) | synthetic | this folder and GitHub | Retained as part of the academic project until I retire the repository | Delete the persona file and any derived copies |
| CONSTRUCTED postings: eval/CONSTRUCTED_*.json, runs/G_fingerprint_change_CONSTRUCTED/, runs/H_escalation_CONSTRUCTED/ | synthetic | this folder and GitHub | Retained as reproducible evaluation evidence until I retire the repository | Delete the constructed fixtures and associated run records |
| My approval record: runs/approvals.jsonl (my name and approval times) | personal (mine) | this folder and GitHub | Until grading and any applicable grade-review period are complete | Delete the local and tracked approval records and review Git history for remaining personal information |
| My real résumé, contacts, job tracker, chat transcripts | personal | my machine only; never in this folder or GitHub | Only as long as needed for my personal job search and academic work | Manually delete the relevant files and review any backups or external services where copies may exist |
| .venv/ and caches | not data | my machine only (.gitignore) | until I delete the folder | rm -rf |

I understand that deleting a tracked file from GitHub does not automatically remove it from previous commits, forks, clones, or downloaded submission archives. If complete removal is necessary, I must address repository history and request removal of copies outside my control. I cannot guarantee deletion of copies held by others.

## 2. Owners

- Who decides what the agent may do: I, Meena Periasamy, am responsible for defining the agent's scope, permitted data sources, request limits, approval conditions, and acceptable actions. Claude Code assists with implementation and documentation but does not have independent authority to change these boundaries or approve proposals.
- Who can pause it, and how: I can pause the agent by interrupting its execution using Ctrl+C, withholding approval, or choosing not to execute further commands. I can also restrict its permitted hosts and request budgets through config/run.json. The agent does not have permission to override my decision to stop.

## 3. Never

The agent may never do the following. For each, the place it is stopped, or "not in the code at all":

- apply to a job: Not in the code at all. The agent is limited to retrieving, evaluating, and proposing job postings. Approval of a proposal does not authorize a job application.
- email or message anyone: Not in the code at all. The agent has no email, messaging, or recruiter outreach functionality.
- log in anywhere: Not in the code at all. The agent uses public endpoints without credentials, authentication tokens, or login sessions.
- fetch beyond the allow-list (boards-api.greenhouse.io, careers.datadoghq.com; config/run.json, src/policy.py): Restricted through the configured host allow-list and request policy. Requests outside the permitted scope must not be executed. I must review and explicitly authorize any future change to this boundary.
- store another person's data: Not an authorized function of the agent. I restrict the project to public job-posting information, synthetic evaluation data, and my own approval records. If another person's personal information appears unexpectedly in a public response, I must stop, review it, and remove or redact it before further storage or publication.
- approve its own proposal, or send a draft without me: APPROVAL.md, src/gate.py, and scripts/approve.py define the human approval boundary. I am the only authorized approver, and approval must be tied to the exact proposal fingerprint and scope. The agent cannot legitimately authorize its own proposal. Sending drafts or external messages is not implemented.

## 4. People

- People whose data touches this project: I am the identified human participant whose name and approval timestamps are intentionally recorded. Jordan Lee is a fictional persona. The project also processes publicly available employer job descriptions, but it does not intentionally collect applicants' or recruiters' personal information.
- How they consented: I voluntarily authorized the inclusion of my own name and approval records for academic evidence. Jordan Lee is fictional and consented to nothing. Simulated people are not consent. Public availability of employer information does not automatically establish consent from individuals whose information might appear in that material.
- How someone affected could contest a result: An affected person could contact me directly or raise an issue through the GitHub repository without publicly disclosing sensitive information. I would review the relevant source, evaluation decision, and evidence record, pause the affected workflow if necessary, and correct or remove unsupported or inappropriate information. I would not treat an automated classification as a final judgment about a person.

## 5. Deferral: one case where the responsible output is "stop and ask a person"

Case: A job posting contains a security-clearance requirement that the agent cannot reliably interpret or establish eligibility for. Instead of assuming that the fictional persona satisfies the requirement, the agent must escalate the case and prevent it from proceeding as an ordinary eligible proposal.

Who to ask, and why the agent and I should not decide it alone: For a real job search, I would seek clarification from the employer's authorized recruiting or security-clearance representative. If the requirement also involves immigration or work-authorization eligibility, I would consult an appropriately qualified immigration adviser. Neither the agent nor I should infer legal eligibility or clearance status from ambiguous job-posting language. For this constructed evaluation, no real employer or applicant needs to be contacted.

Record: runs/H_escalation_CONSTRUCTED.txt records the verdict ESCALATED SECURITY_CLEARANCE on a CONSTRUCTED posting. This demonstrates that the agent stopped and escalated the case rather than making an unsupported eligibility decision. It does not establish that any real applicant qualifies for security clearance.