# Architecture (planned)

This document describes the **intended** architecture. No services are implemented yet.

## Purpose

ReconLens will reconcile payment, settlement, refund, adjustment, fee/tax, and bank-statement data, identify mismatches, compute confidence scores in code, and use AI only to explain and investigate exceptions.

## High-level shape

```text
[Operator dashboard (React / TypeScript / Vite)]
                 |
                 v
[HTTP API (FastAPI)]
        |                \
        v                 v
[Application services]  [Audit]
        |
        +--> [Reconciliation engine]  <-- deterministic money, matching, status
        |
        +--> [PostgreSQL]             <-- system of record
        |
        +--> [AI assistance]          <-- explanations only; evidence-backed
```

PostgreSQL is the system of record. Redis is not assumed; add it only if a later ADR justifies it.

## Financial design principle

Deterministic code owns:

- transaction amounts, fees, taxes, totals
- settlement differences
- matching and tolerances
- identifiers and dates
- reconciliation status

AI may assist with:

- ambiguous matching suggestions
- exception classification
- root-cause analysis
- natural-language explanations
- investigation assistance

AI must never be the authoritative source for financial calculations. Every AI-generated conclusion must cite underlying evidence produced by the engine or stored records.

## Planned backend packages

| Package | Responsibility |
|---------|----------------|
| `api` | HTTP routes and dependency wiring |
| `core` | Settings, logging, shared constants |
| `models` | SQLAlchemy models |
| `schemas` | Pydantic contracts |
| `services` | Ingestion, orchestration, persistence use cases |
| `reconciliation` | Matching, arithmetic, confidence scoring, status |
| `ai` | LLM-assisted analysis bound to evidence |
| `audit` | Immutable-style traces of runs and decisions |

## Data flow (planned)

1. Ingest source files or platform extracts into raw storage, then process into canonical records.
2. Run deterministic reconciliation: match, compute differences, apply tolerances, assign status and confidence.
3. Persist results, exceptions, and evidence.
4. Optionally request AI analysis on exceptions; store explanations linked to evidence IDs.
5. Present runs and exceptions in the dashboard; assistant queries read the same stored evidence.

## Testing (planned)

- Pytest for API, reconciliation engine, and integration tests
- Engine tests must cover arithmetic and matching without calling an LLM
- Integration tests will cover persistence and API contracts once those exist

## Related docs

- [Architecture Decision Records](../decisions/README.md)
- [Security / threat model](../security/README.md)
- API docs will live in `docs/api/` when the API is designed
