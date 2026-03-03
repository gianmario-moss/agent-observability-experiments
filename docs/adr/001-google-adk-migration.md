# ADR-001: Migration from google-genai SDK to Google ADK

**Status:** Accepted
**Date:** 2026-01-29
**Deciders:** Development Team
**Technical Story:** Receipt Chasing Agent Implementation

## Context

During the implementation of the receipt chasing agent, we initially used the `google-genai` SDK for direct interaction with Gemini models. However, we identified an opportunity to leverage Google's Agent Development Kit (ADK), a higher-level framework specifically designed for building agentic applications.

### Initial Implementation (google-genai)

The initial implementation required manual management of:
- Gemini client initialization
- Conversation history tracking
- Function calling loops
- Session management
- Tool response handling
- Error handling and retries

**Code Complexity:**
- Agent class: ~180 lines
- Manual conversation management
- Custom test harness
- DIY developer experience

### Discovery of ADK

While researching best practices, we discovered that Google ADK:
1. Provides a framework specifically for building agents
2. Includes automatic function calling
3. Has built-in CLI tools (`adk run`, `adk web`)
4. Offers native Datadog integration support
5. Follows industry best practices
6. Reduces boilerplate significantly

## Decision

**We decided to migrate from `google-genai` SDK to Google ADK (Agent Development Kit).**

### Rationale

1. **Code Simplification:** ADK reduced agent code by 73% (180 → 50 lines)
2. **Framework Benefits:** Automatic conversation and function call management
3. **Developer Experience:** Built-in CLI and web UI for testing
4. **Best Practices:** Framework enforces proven patterns
5. **Observability:** Native integration with monitoring tools
6. **Maintainability:** Less custom code to maintain
7. **Future-Proof:** ADK is the recommended approach for agentic apps

## Alternatives Considered

### Alternative 1: Keep google-genai SDK

**Pros:**
- Already implemented and working
- Direct control over all aspects
- Lower-level flexibility

**Cons:**
- 180 lines of manual code
- Custom conversation management
- Manual function calling loop
- No built-in developer tools
- More maintenance burden
- Not following Google's recommended approach

**Decision:** Rejected due to complexity and maintenance burden

### Alternative 2: Use LangChain

**Pros:**
- Popular framework
- Large ecosystem
- Vendor-agnostic

**Cons:**
- Another framework to learn
- Less tight integration with Gemini
- More dependencies
- Not Google's recommended path

**Decision:** Rejected in favor of Google's native solution

### Alternative 3: Build Custom Framework

**Pros:**
- Complete control
- Tailored to our needs

**Cons:**
- Significant development effort
- Maintenance burden
- Reinventing the wheel
- Missing ecosystem benefits

**Decision:** Rejected as unnecessary

## Implementation

### Migration Steps

1. **Install ADK:**
   ```bash
   pip install google-adk
   ```

2. **Simplify Tools:**
   - Remove type declaration wrappers
   - Keep simple Python functions
   - Rely on docstrings for descriptions

3. **Rewrite Agent:**
   ```python
   # Before: 180 lines
   class ReceiptChaserAgent:
       def __init__(...): ...
       def handle_user_query(...): ...
       # Manual everything

   # After: 50 lines
   root_agent = Agent(
       name="receipt_chaser",
       model="gemini-2.5-flash",
       instruction=SYSTEM_INSTRUCTION,
       tools=[...],
   )
   ```

4. **Update Configuration:**
   ```bash
   GOOGLE_GENAI_USE_VERTEXAI=TRUE
   ```

5. **Remove Manual Code:**
   - Deleted Runner/Session management
   - Deleted function calling loops
   - Deleted custom CLI

6. **Leverage ADK CLI:**
   - Use `adk run` for CLI
   - Use `adk web` for UI

### Migration Results

| Metric | Before | After | Change |
|--------|--------|-------|--------|
| Agent Code Lines | 180 | 50 | -73% |
| Manual Session Mgmt | Yes | No | -100% |
| Manual Function Calls | Yes | No | -100% |
| Custom CLI | Yes | No | -100% |
| Developer UI | Custom | Built-in | Better |

## Consequences

### Positive

1. **Dramatic Code Reduction:** 73% less code in agent definition
2. **Better DX:** Built-in `adk run` and `adk web` commands
3. **Automatic Management:** Conversation, sessions, function calls all handled
4. **Best Practices:** Framework guides proper implementation
5. **Faster Development:** Less boilerplate to write and maintain
6. **Easier Testing:** Built-in web UI for interactive testing
7. **Future Features:** Access to ADK ecosystem improvements

### Negative

1. **Learning Curve:** Team needs to learn ADK patterns
2. **Framework Dependency:** Tied to Google's ADK lifecycle
3. **Less Control:** Some low-level control abstracted away
4. **Documentation:** ADK docs less mature than genai SDK

### Neutral

1. **Same Model:** Still using Gemini (via Vertex AI)
2. **Same Tools:** Tool implementations unchanged
3. **Same Backend:** Mock database unchanged
4. **Migration Effort:** ~2 hours of refactoring

## Compliance

### Requirements Met

- ✅ All functional requirements maintained
- ✅ Tool functionality preserved
- ✅ Conversation management improved
- ✅ Datadog integration ready
- ✅ Testing capabilities enhanced

### Technical Debt

**Reduced:**
- Eliminated manual session management code
- Removed custom CLI implementation
- Simplified error handling

**Introduced:**
- None (framework handles complexities)

## Monitoring

### Success Metrics

1. **Code Maintainability:** Track lines of code over time
2. **Development Velocity:** Measure time to add new features
3. **Bug Rate:** Monitor issues related to conversation/session management
4. **Developer Satisfaction:** Team feedback on ADK usage

### Current Status (Post-Migration)

- ✅ All tests passing
- ✅ Agent functional via `adk run` and `adk web`
- ✅ Code reduced by 73%
- ✅ Developer experience improved
- ✅ Ready for production

## References

- [Google ADK Documentation](https://google.github.io/adk-docs/)
- [ADK Python Quickstart](https://google.github.io/adk-docs/get-started/python/)
- [Original Specification](../specs/SPECIFICATION.md)
- [Implementation Report](../IMPLEMENTATION_REPORT.md)

## Notes

### Key Learnings

1. **ADK CLI is Key:** Don't try to manually use Runner/Sessions
2. **Simple Tools Win:** Plain functions with docstrings work best
3. **Trust the Framework:** Let ADK manage complexity
4. **Documentation Gaps:** Some ADK APIs poorly documented (solved via examples)

### Future Considerations

- Monitor ADK updates for new features
- Contribute to ADK community if gaps found
- Evaluate other ADK features (evaluation, deployment)

---

**Document Control:**
- ADR Number: 001
- Status: Accepted
- Date: 2026-01-29
- Supersedes: None
- Superseded By: None
- Related: ADR-002 (future: model selection)
