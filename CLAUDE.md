# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Receipt Chasing Agent** - An intelligent agent built with Google ADK and Datadog LLM Observability that helps users track credit card transactions and chase missing receipts.

**Status:** ✅ Production-ready
**Framework:** Google Agent Development Kit (ADK)
**LLM:** Google Gemini 2.5 Flash (Vertex AI)
**Observability:** Datadog LLM Observability

## Development Philosophy: Spec-Driven Development

This project follows **spec-driven development** principles:

1. **Requirements First:** Define WHAT to build in `requirements.md` before anything else
2. **Plan Second:** Design HOW to build in `plan.md` based on approved requirements
3. **Implementation Third:** Document WHAT was built in `implementation.md` after completion
4. **Architecture Decisions:** Major decisions require an ADR (Architecture Decision Record)
5. **Test Before Ship:** All components must be tested before marking as complete

**📖 Full Guide:** See [docs/specs/README.md](docs/specs/README.md) for complete spec-driven development guide

## Document Hierarchy

Each feature/component has its own specification folder under `docs/specs/` containing three key documents:

### 1. Requirements (WHAT to Build)
**File:** `docs/specs/[feature-name]/requirements.md`

**Purpose:** Define business requirements and success criteria

**Contains:**
- Business context and problem statement
- Functional requirements
- Non-functional requirements
- User stories
- Success criteria
- Acceptance tests

**When to Update:**
- Adding new features
- Changing business requirements
- Modifying success criteria
- Updating scope

**Process:**
1. Read current requirements
2. Define new requirements or modify existing
3. Get stakeholder approval
4. Proceed to plan phase

### 2. Plan (HOW to Build It)
**File:** `docs/specs/[feature-name]/plan.md`

**Purpose:** Define technical architecture and implementation approach

**Contains:**
- System architecture
- Technology stack decisions
- Data models
- Tool/API specifications
- Testing strategy
- Implementation phases

**When to Update:**
- Changing architecture
- Adopting new technologies
- Modifying data models
- Adding new APIs/tools

**Process:**
1. Read requirements
2. Design technical solution
3. Document architecture decisions
4. Get technical approval
5. Proceed to implementation

### 3. Implementation (WHAT Was Built)
**File:** `docs/specs/[feature-name]/implementation.md`

**Purpose:** Document actual implementation and current state

**Contains:**
- Implementation overview
- Test results
- Performance metrics
- Known limitations
- Lessons learned
- Deployment status

**When to Update:**
- After implementing features
- After completing tests
- When metrics change
- When learning lessons
- After deployments

**Process:**
1. Implement according to plan
2. Test thoroughly
3. Document what was built
4. Record metrics and results
5. Update version/date

### 4. Architecture Decision Records (ADRs)
**Location:** `docs/adr/`

**Purpose:** Document WHY architectural decisions were made

**When to Create:**
- Framework/library changes (e.g., google-genai → google-adk)
- Database technology changes
- Deployment architecture changes
- Major design pattern changes
- Security architecture decisions

**Template:**
```markdown
# ADR-XXX: [Title]

**Status:** Proposed/Accepted/Deprecated/Superseded
**Date:** YYYY-MM-DD

## Context
[What is the issue we're facing?]

## Decision
[What are we going to do?]

## Alternatives Considered
[What other options did we evaluate?]

## Consequences
[What becomes easier or harder?]
```

**Process:**
1. Create new ADR file: `docs/adr/XXX-title.md`
2. Number sequentially (001, 002, 003, etc.)
3. Fill in all sections
4. Update `docs/adr/README.md` index
5. Link from related documentation

### 3. Implementation Report
**File:** `docs/IMPLEMENTATION_REPORT.md`

**Purpose:** Document HOW things were built and current status

**When to Update:**
- After implementing features
- After completing test phases
- When updating metrics
- After deployment changes
- When lessons are learned

**Process:**
1. Read current report
2. Update relevant sections
3. Update version/date
4. Maintain consistency with spec

## Standard Development Workflow

### Adding a New Feature

```bash
# 1. Read current requirements
Read: docs/specs/receipt-chaser-agent/requirements.md

# 2. Update requirements (if new feature)
Edit: docs/specs/receipt-chaser-agent/requirements.md
  - Add functional requirements
  - Define user stories
  - Set success criteria

# 3. Read and update technical plan
Read: docs/specs/receipt-chaser-agent/plan.md
Edit: docs/specs/receipt-chaser-agent/plan.md
  - Design architecture
  - Define data models
  - Specify tools/APIs

# 4. If major architectural change, create ADR
Create: docs/adr/XXX-feature-name.md
Update: docs/adr/README.md

# 5. Implement the feature
Edit: src/[relevant files]

# 6. Test the feature
Run: python test_adk_simple.py
Or: adk run src.agent

# 7. Update implementation report
Edit: docs/specs/receipt-chaser-agent/implementation.md
  - Update component sections
  - Add test results
  - Update metrics

# 8. Update main README if needed
Edit: README.md
```

### Modifying Existing Features

```bash
# 1. Check requirements first
Read: docs/specs/receipt-chaser-agent/requirements.md

# 2. Determine if requirements change
If YES:
  - Update requirements.md
  - Update plan.md if architecture changes
If NO:
  - Proceed to plan

# 3. Check technical plan
Read: docs/specs/receipt-chaser-agent/plan.md
Update if architecture changes

# 4. Make code changes
Edit: src/[relevant files]

# 5. Test changes
Run: adk run src.agent

# 6. Document in implementation
Edit: docs/specs/receipt-chaser-agent/implementation.md
```

### Making Architectural Decisions

```bash
# 1. Identify the architectural decision needed
Example: Switching from SQLite to PostgreSQL

# 2. Research alternatives
- Document pros/cons of each option
- Consider impact on existing code
- Evaluate team expertise required

# 3. Create ADR
Create: docs/adr/XXX-decision-title.md
  - Fill in context
  - Document alternatives
  - State decision
  - List consequences

# 4. Update specification
Edit: docs/specs/SPECIFICATION.md
  - Update architecture diagrams
  - Update configuration sections
  - Update deployment instructions

# 5. Implement the change
Edit: src/[relevant files]

# 6. Update implementation report
Edit: docs/IMPLEMENTATION_REPORT.md
  - Document what changed
  - Update metrics
  - Add lessons learned

# 7. Update ADR index
Edit: docs/adr/README.md
```

## Project Structure

```
agent-observability-experiments/
├── src/
│   ├── agent/
│   │   ├── __init__.py          # Exports root_agent
│   │   ├── receipt_chaser.py    # ADK agent definition
│   │   └── tools.py             # Tool implementations
│   ├── backend/
│   │   ├── models.py            # Pydantic data models
│   │   └── mock_database.py    # In-memory database
│   ├── observability/
│   │   └── datadog_integration.py  # Datadog wrapper
│   └── scenarios/
│       ├── test_scenarios.py    # Test scenarios
│       └── scenario_runner.py   # Legacy runner
├── docs/
│   ├── README.md                # Documentation index
│   ├── specs/
│   │   ├── README.md            # Spec-driven development guide
│   │   └── receipt-chaser-agent/
│   │       ├── requirements.md  # Business requirements
│   │       ├── plan.md          # Technical design
│   │       └── implementation.md # Current state
│   ├── adr/                     # Architecture Decision Records
│   │   ├── README.md            # ADR index
│   │   └── 001-*.md            # Individual ADRs
│   └── archive/                 # Historical documents
├── .env                         # Environment configuration
├── requirements.txt             # Python dependencies
└── README.md                    # Project overview
```

## Key Commands

### Development
```bash
# Activate environment
source .venv/bin/activate

# Run agent (CLI)
adk run src.agent

# Run agent (Web UI)
adk web --port 8000

# Quick test
python test_adk_simple.py

# Install dependencies
pip install -r requirements.txt
# or
uv pip install -r requirements.txt
```

### Testing
```bash
# Test backend components
python -c "from src.backend.mock_database import get_database_instance; print('OK')"

# Test tools
python -c "from src.agent.tools import get_account_summary; print('OK')"

# Test agent import
python -c "from src.agent import root_agent; print(root_agent.name)"
```

### Documentation
```bash
# View specification
cat docs/specs/SPECIFICATION.md

# View implementation report
cat docs/IMPLEMENTATION_REPORT.md

# List ADRs
ls docs/adr/

# View ADR
cat docs/adr/001-google-adk-migration.md
```

## Configuration

### Environment Variables
**File:** `.env`

**Required:**
```bash
GOOGLE_GENAI_USE_VERTEXAI=TRUE
GOOGLE_CLOUD_PROJECT=vanta-staging
GOOGLE_CLOUD_LOCATION=europe-west3
```

**Optional - Observability Providers:**

Choose ONE provider (Datadog takes priority if both are enabled):

**Datadog:**
```bash
DD_LLMOBS_ENABLED=1
DD_API_KEY=<your-key>
DD_SITE=datadoghq.eu
DD_LLMOBS_ML_APP=receipt-chaser-agent
DD_LLMOBS_MANUAL_INIT=1
```

**Langfuse:**
```bash
LANGFUSE_ENABLED=1
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_BASE_URL=https://cloud.langfuse.com
```

### Observability Providers

**Datadog:**
- File: `src/observability/datadog_integration.py`
- Env vars: `DD_LLMOBS_ENABLED`, `DD_API_KEY`, `DD_SITE`
- Modes: Manual + automatic (ddtrace-run)

**Langfuse:**
- File: `src/observability/langfuse_integration.py`
- Env vars: `LANGFUSE_ENABLED`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_BASE_URL`
- Mode: Automatic via OpenInference

**Priority:** Datadog > Langfuse > None

### Model Configuration
**Current:** gemini-2.5-flash
**Location:** `src/agent/receipt_chaser.py`

To change model:
1. Update specification
2. Update `root_agent.model`
3. Update `.env` if needed
4. Test with new model

## Code Style Guidelines

### Python
- Follow PEP 8
- Use type hints
- Write docstrings for all public functions
- Keep functions focused and small

### ADK Agent Pattern
```python
# Good: Simple, declarative
root_agent = Agent(
    name="agent_name",
    model="gemini-2.5-flash",
    instruction="Clear instructions...",
    tools=[tool1, tool2],
)

# Bad: Complex, imperative
class CustomAgent:
    def __init__(self):
        # Manual setup...
```

### Tools Pattern
```python
# Good: Simple function with docstring
def get_data(user_id: str) -> dict:
    """Get data for a user.

    Args:
        user_id: User identifier

    Returns:
        Dictionary with user data
    """
    return {"data": "value"}

# Bad: Complex class-based tool
class DataTool:
    def __init__(self):
        pass
    def execute(self, params):
        # Complex logic...
```

## Testing Requirements

### Before Committing
- ✅ Agent imports successfully
- ✅ All tools return proper JSON
- ✅ Backend components functional
- ✅ No syntax errors
- ✅ Environment configuration valid

### Before Marking Feature Complete
- ✅ Specification updated
- ✅ Implementation working
- ✅ Interactive test passed (adk run or adk web)
- ✅ Implementation report updated
- ✅ ADR created (if architectural change)

## Common Tasks

### Adding a New Tool

1. **Update Specification:**
   ```markdown
   ### 3.X new_tool_name
   **Purpose:** What it does
   **Parameters:** ...
   **Returns:** ...
   ```

2. **Implement Tool:**
   ```python
   # src/agent/tools.py
   def new_tool_name(param: str) -> Dict:
       """Tool description.

       Args:
           param: Parameter description

       Returns:
           Result dictionary
       """
       # Implementation
       return {"result": "value"}
   ```

3. **Register Tool:**
   ```python
   # src/agent/receipt_chaser.py
   root_agent = Agent(
       # ...
       tools=[
           existing_tool1,
           existing_tool2,
           new_tool_name,  # Add here
       ],
   )
   ```

4. **Test:**
   ```bash
   adk run src.agent
   # Try: "Use the new_tool_name for user_123"
   ```

5. **Update Documentation:**
   - Implementation report: Add to section 2.2
   - README: Add to tools list

### Changing the LLM Model

1. **Update Specification:**
   ```markdown
   ## 4. Agent Configuration
   ### 4.2 Model Configuration
   - **Model:** new-model-name
   ```

2. **Update Code:**
   ```python
   # src/agent/receipt_chaser.py
   root_agent = Agent(
       model="new-model-name",
       # ...
   )
   ```

3. **Create ADR (if significant change):**
   ```markdown
   # docs/adr/002-model-change.md
   # ADR-002: Migration to New Model
   ...
   ```

4. **Test:**
   ```bash
   adk run src.agent
   ```

5. **Update Documentation:**
   - Implementation report
   - README if needed

## Important Notes

### Do Not
- ❌ Skip specification updates
- ❌ Make architectural changes without ADRs
- ❌ Commit untested code
- ❌ Leave documentation out of sync
- ❌ Modify archived documents

### Always
- ✅ Read specification before coding
- ✅ Create ADRs for major decisions
- ✅ Test before committing
- ✅ Update implementation report
- ✅ Keep docs in sync with code

### When in Doubt
1. Check `docs/specs/SPECIFICATION.md`
2. Review relevant ADRs in `docs/adr/`
3. Read implementation report for current state
4. Ask before making major changes

## Quick Reference Links

- **[Documentation Index](docs/README.md)** - All documentation
- **[Receipt Chaser Spec](docs/specs/receipt-chaser-agent/README.md)** - Spec overview
  - [Requirements](docs/specs/receipt-chaser-agent/requirements.md) - WHAT to build
  - [Plan](docs/specs/receipt-chaser-agent/plan.md) - HOW to build
  - [Implementation](docs/specs/receipt-chaser-agent/implementation.md) - WHAT was built
- **[ADR Index](docs/adr/README.md)** - WHY decisions were made
- **[Project README](README.md)** - Getting started

## Spec Folder Structure

When creating a new feature spec:
```
docs/specs/[feature-name]/
├── README.md           # Spec overview
├── requirements.md     # WHAT: Business requirements
├── plan.md             # HOW: Technical design
└── implementation.md   # BUILT: Current state
```

---

**Last Updated:** 2026-01-29
**Spec-Driven Development:** Requirements → Plan → Implementation → Validation
