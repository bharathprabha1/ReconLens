# ReconLens

AI-powered settlement intelligence and reconciliation platform for Razorpay.

## Problem statement

Payment, settlement, refund, adjustment, fee, tax, and bank-statement records often disagree. Manual investigation is slow, error-prone, and hard to audit. Finance teams need a repeatable way to match records, surface mismatches, score confidence, and explain discrepancies without treating a language model as the source of financial truth.

## High-level solution

ReconLens will ingest settlement-related datasets, run deterministic matching and arithmetic in code, flag exceptions with confidence scores, and use AI only to assist investigation (ambiguous matching hints, classification, root-cause narrative, and a natural-language assistant). Every AI conclusion must be traceable to stored evidence. Amounts, fees, taxes, totals, settlement differences, matching, tolerances, identifiers, dates, and reconciliation status stay in deterministic services.

## Development status

**Initial Setup** — repository structure and documentation only. Application code, dependencies, APIs, UI, and integrations are not implemented yet.

## Planned technology stack

### Backend

- Python 3.13
- FastAPI
- PostgreSQL
- SQLAlchemy
- Alembic
- Pydantic

### Frontend

- React
- TypeScript
- Vite
- Modern dashboard UI

### Infrastructure

- Docker
- Docker Compose
- Redis only if later justified

### Testing

- Pytest
- Backend API tests
- Reconciliation engine tests
- Integration tests

### AI

- LLM-assisted exception analysis
- Natural-language reconciliation assistant
- AI is never the authoritative source for financial calculations

## Planned architecture

A FastAPI backend will own ingestion, persistence, the reconciliation engine, audit trails, and an AI assistance layer that consumes engine outputs. A React dashboard will present runs, exceptions, evidence, and explanations. PostgreSQL is the system of record. See [docs/architecture/README.md](docs/architecture/README.md).

## Planned modules

| Area | Role |
|------|------|
| `backend/app/api` | HTTP API surface |
| `backend/app/core` | Configuration, shared utilities |
| `backend/app/models` | Persistence models |
| `backend/app/schemas` | Request/response contracts |
| `backend/app/services` | Application services |
| `backend/app/reconciliation` | Deterministic matching, arithmetic, status |
| `backend/app/ai` | Assistive analysis and explanations |
| `backend/app/audit` | Traceability of decisions and evidence |
| `frontend` | Operator dashboard |
| `data` | Raw, processed, and sample datasets |
| `docs` | Architecture, API, ADRs, security |
| `scripts` | Operational helpers |

## Security

Secrets must never be committed. Use `.env` locally (see `.env.example` for variable names only). Do not commit API keys, passwords, webhook secrets, or live financial extracts. See [docs/security/README.md](docs/security/README.md).

## License

See [LICENSE](LICENSE).
