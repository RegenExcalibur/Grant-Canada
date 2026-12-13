# Grant-Canada | CIVITAS CANADA
Canadian Business Grants and Schooling Grants

**REX-CIVITAS-Ω-001 | Genesis 0.1.0 | Apache-2.0**

An independent RegenExcalibur initiative for accessible Canadian funding discovery, explainable preliminary eligibility, and eventual authorized application orchestration. Initial scope: business and education; planned expansion to benefits and other assistance. Federal, Alberta and Edmonton are proposed pilot jurisdictions, not participating partners.

## Current capabilities
- Dependency-free reference eligibility evaluator for synthetic requirements.
- Official source directory (links only; no validated programme dataset yet).
- Governance, threat model, roadmap and manually reviewable delivery process.
- Proposed CI using standard public-repository runners; no hosted service or secrets required.

## Run locally
Python 3.11+:
```sh
python -m unittest discover -s tests -v
python scripts/check_genesis.py
```

## Roadmap and governance
Read [ROADMAP.md](ROADMAP.md), [AGENTS.md](AGENTS.md), [architecture](docs/ARCHITECTURE.md), [compliance](docs/COMPLIANCE.md), [security](SECURITY.md), [government proposal](docs/GOVERNMENT_PROPOSAL.md) and [source registry](data/sources.json).

## Boundaries
Not an official government service. No production identity, live submission, agency messages, financial advice or approval decisions. Do not upload personal information. The government programme owner determines eligibility and awards. Apache-2.0 applies to project contributions, not external data or marks. No paid resources without explicit approval.
