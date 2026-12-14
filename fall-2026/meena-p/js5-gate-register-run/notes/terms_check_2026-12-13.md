# Terms and robots check before the live run (Meena Periasamy, 2026-12-13)

Checked by hand in a browser before scripts/live_run.py and scripts/controlled_failure.py --live were run.

- careers.datadoghq.com/robots.txt: The file contains a sitemap declaration and no explicit Disallow directive for /detail/ pages. However, the absence of a restriction in robots.txt does not constitute unrestricted permission to scrape the website.
- boards-api.greenhouse.io (public job-board API, no login): The official Greenhouse Job Board API documentation provides public GET endpoints for retrieving published job listings without authentication. Requests may be subject to rate limits.
- Requests the run may send: 1 listing GET to boards-api.greenhouse.io; at most 10 posting-page GETs for tonight's batch and at most 4 for the controlled failure on careers.datadoghq.com (config/run.json max_requests_per_board 15). GET only, no credentials, no login, no form submissions.
- My decision: Conditional GO. I consider the proposed run appropriately bounded because it uses a documented public API and a limited number of read-only posting-page checks. I will proceed only after confirming that the applicable website terms do not prohibit these requests. I will stop if I encounter access restrictions, rate limiting, or requests outside the approved scope.