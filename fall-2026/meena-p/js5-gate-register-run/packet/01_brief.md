# 01 Brief

The agent reads the public Greenhouse job board for datadog, filters every posting with two watchers
(Watcher A: the JS3 filter rules; Watcher B: a location, sponsorship and pay rubric), checks the page of
each posting kept by both, and builds a shortlist that counts only after a person approves its exact
fingerprint. It never applies, emails, messages or logs in. The job-seeker is fictional: Jordan Lee, an
entry-level data or ML candidate in the US. The night's result, on 2026-12-14 UTC: 405 postings were
fetched, Watcher A kept none, nothing was proposed, and the gate said REFUSED EMPTY_PROPOSAL
([runs/L_20261214T005759Z/LIVE_RUN.txt](../runs/L_20261214T005759Z/LIVE_RUN.txt)).

- [README.md](../README.md): what ran, which inputs were SEEDED, CONSTRUCTED or live, and the commands.
- [JS1 CONTRACT.md](https://github.com/meenuviji/info-7375-prompt-engineering-for-generative-ai/blob/7364691587b14542cf7bedd3d74a846e4dbda1c8/fall-2026/meena-p/js1-contract-and-watch/CONTRACT.md) (pinned): the original contract for what the agent may and may not do.
- [JS3 FILTER.md](https://github.com/meenuviji/info-7375-prompt-engineering-for-generative-ai/blob/7364691587b14542cf7bedd3d74a846e4dbda1c8/fall-2026/meena-p/js3-filter-tool-score/FILTER.md) (pinned): the persona and the filter rules Watcher A still runs (copied unchanged as `src/FILTER.md`).
