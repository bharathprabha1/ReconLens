# Architecture Decision Records

This directory holds Architecture Decision Records (ADRs) for ReconLens.

## Status

**Initial Setup.** No ADRs have been accepted yet.

## How to add an ADR

Create a numbered Markdown file, for example `0001-short-title.md`, using this outline:

```markdown
# ADR NNNN: Title

- Status: Proposed | Accepted | Superseded
- Date: YYYY-MM-DD

## Context

What problem or constraint prompted this decision?

## Decision

What was chosen?

## Consequences

What becomes easier, harder, or out of scope?

## Alternatives considered

What was rejected and why?
```

## Expected early ADRs (not yet written)

- System of record: PostgreSQL
- Money and matching: deterministic engine only
- AI: assistive, evidence-linked, never authoritative for amounts
- Redis: omit unless a later ADR justifies it
- How payment-platform APIs will be used (only after official docs are reviewed)
