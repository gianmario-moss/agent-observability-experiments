# Archived Tests

This folder contains tests from the old google-genai SDK implementation, before migration to Google ADK.

## Files

- **test_agent.py** - Integration tests for old ReceiptChaserAgent class
- **test_adk_agent.py** - ADK tests for old ReceiptChaserAgent class

## Status

These tests reference the `ReceiptChaserAgent` class which was removed during the ADK migration (see [ADR-001](../../docs/adr/001-google-adk-migration.md)).

The current implementation uses a simple `root_agent` pattern exported from `src.agent` and tested via:
- ADK CLI: `adk run src.agent`
- ADK Web UI: `adk web`
- Simple verification: `tests/test_adk_simple.py`

## History

- **Created:** 2026-01-29
- **Archived:** 2026-01-30
- **Reason:** ADK migration simplified agent implementation
