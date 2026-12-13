# Security policy
Genesis is an independent research prototype, not an authorized government system. Report vulnerabilities privately through GitHub private vulnerability reporting if enabled; otherwise contact repository maintainers via GitHub without sensitive details. Do not post exploit payloads, credentials or personal records publicly.
## Threats and controls
- Forged programme source: allowlisted official URLs, rights check, hashes, review, quarantine, freshness checks.
- Prompt injection: untrusted source text cannot execute actions or change policy; no agent secrets in ingestion.
- Identity theft and overcollection: anonymous first, minimal verified attributes, approved identity providers.
- Cross-case leaks: deny-by-default resource authorization, tenant isolation, audit and adversarial tests.
- Forged correspondence and replay: agency authentication, verified case binding, event IDs, timestamp and replay checks.
- Supply-chain compromise: exact action SHAs, minimal token permissions, no privileged untrusted PR execution, dependency review, secret scanning.
- Budget abuse: standard public Linux runner only, no cache/artifact uploads, no scheduled/paid workloads, explicit approval before any spending.
## Release gates
No live personal information, government integration, deployments or official branding absent approvals. Main protection/rulesets, independent review and required exact-head checks must be configured by owner and verified. Maintain incident plan, notification duties, data deletion and recovery runbooks before pilot. No assurances of production security.
