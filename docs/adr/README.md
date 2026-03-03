# Architecture Decision Records (ADR)

This directory contains Architecture Decision Records (ADRs) for the Receipt Chasing Agent project.

## What is an ADR?

An Architecture Decision Record (ADR) is a document that captures an important architectural decision made along with its context and consequences. ADRs help teams:

- Understand why decisions were made
- Onboard new team members
- Revisit decisions with full context
- Track architectural evolution

## ADR Format

Each ADR follows this structure:

- **Title:** Short noun phrase
- **Status:** Proposed, Accepted, Deprecated, Superseded
- **Context:** What is the issue we're facing?
- **Decision:** What are we going to do?
- **Consequences:** What becomes easier or harder?

## Active ADRs

| Number | Title | Status | Date |
|--------|-------|--------|------|
| [001](001-google-adk-migration.md) | Migration from google-genai SDK to Google ADK | Accepted | 2026-01-29 |
| [002](002-datadog-llm-observability-architecture.md) | Datadog LLM Observability Architecture | Accepted | 2026-02-02 |
| [003](003-langfuse-observability-integration.md) | Langfuse Observability Integration | Accepted | 2026-02-02 |

## Superseded ADRs

None yet.

## Creating New ADRs

1. **Copy template:** Use the latest ADR as a template
2. **Number sequentially:** Next available number (002, 003, etc.)
3. **Fill sections:** Context, Decision, Consequences
4. **Link related docs:** Reference specs, reports, other ADRs
5. **Update this index:** Add to table above

## Related Documentation

- [Technical Specification](../specs/SPECIFICATION.md)
- [Implementation Report](../IMPLEMENTATION_REPORT.md)
- [Project README](../../README.md)
