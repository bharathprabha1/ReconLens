# Security

## Secrets

Secrets must never be committed. Local configuration belongs in `.env` (not tracked). `.env.example` lists placeholder variable names only.

Do not commit:

- API keys, passwords, webhook secrets
- live settlement or bank extracts
- private keys or certificates

## Threat model (placeholder)

This is an initial placeholder. A full threat model will be written before any production-like deployment.

| Asset | Why it matters | Initial concern | Planned control (later) |
|-------|----------------|-----------------|-------------------------|
| Credentials and secrets | Access to APIs and the database | Accidental commit or leak | `.gitignore`, env-only secrets, rotation |
| Financial records | Integrity of amounts and matches | Tampering or silent overwrite | Deterministic engine, audit trail, least-privilege DB |
| Reconciliation results | Operators act on status and differences | Incorrect status presented as fact | Code-owned arithmetic; tests; no LLM-authored totals |
| AI explanations | Operators may over-trust narrative | Hallucinated causes | Evidence IDs required; label as assistive |
| Operator access | Dashboard and API | Unauthorized views of PII/financial data | Authn/authz (design pending) |
| Ingested files | Malformed or hostile uploads | Parser abuse, data poisoning | Validate schemas; isolate ingest (design pending) |
| Logs | Debug vs disclosure | Secrets or PAN-like data in logs | Log redaction policy (pending) |

## Non-goals for this document

- No claim of a completed security review
- No production hardening checklist until architecture is implemented

## Follow-ups

- Authentication and authorization model
- Data classification and retention
- Audit log immutability expectations
- Dependency and container scanning
