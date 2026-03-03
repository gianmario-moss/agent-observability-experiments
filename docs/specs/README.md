# Specification Guide - Spec-Driven Development

This guide explains how to create and maintain specifications following the **spec-driven development** methodology.

## Philosophy

**Spec-driven development** separates concerns into three distinct documents:

1. **requirements.md** - WHAT to build (business perspective)
2. **plan.md** - HOW to build it (technical perspective)
3. **implementation.md** - WHAT was built (execution perspective)

This separation ensures:
- Clear stakeholder communication
- Independent evolution of business vs technical needs
- Historical tracking of decisions and changes
- Role-based documentation access

## Three-Document Pattern

### Document 1: requirements.md (Business Layer)

**Purpose:** Define business requirements and success criteria

**Audience:** Product managers, stakeholders, business analysts

**Contents:**
```markdown
# [Feature Name] - Requirements

## 1. Business Context
- Problem statement
- Solution vision
- Target users

## 2. Functional Requirements
- FR-1: Requirement 1
- FR-2: Requirement 2
- etc.

## 3. Non-Functional Requirements
- Performance requirements
- Usability requirements
- Security requirements
- Observability requirements

## 4. User Stories
- US-1: As a [user], I want to [action], so that [benefit]
- etc.

## 5. Success Criteria
- Functional success metrics
- Technical success metrics
- Business success metrics

## 6. Out of Scope
- Explicitly not included
- Future phases

## 7. Constraints
- Technical constraints
- Business constraints
- Regulatory constraints

## 8. Dependencies
- External dependencies
- Internal dependencies

## 9. Risks & Mitigations
- Risk table with impact, probability, mitigation

## 10. Acceptance Testing Scenarios
- Happy path tests
- Edge case tests

## 11. Glossary
- Key terms and definitions
```

**When to Create:**
- Starting a new feature
- Planning next phase

**When to Update:**
- Business requirements change
- User needs evolve
- Success criteria adjust
- Scope changes

**Approval Required:** ✅ Yes (stakeholders, product owner)

---

### Document 2: plan.md (Technical Layer)

**Purpose:** Define technical architecture and implementation approach

**Audience:** Developers, architects, technical leads

**Contents:**
```markdown
# [Feature Name] - Technical Plan

## 1. Architecture Overview
- System architecture diagram
- Component interactions
- Technology stack table

## 2. Data Model Design
- Core models (with code examples)
- Database design
- Schema definitions

## 3. API/Tool Specifications
- Function signatures
- Input/output formats
- Error handling

## 4. Agent Configuration (if applicable)
- Agent setup code
- System instructions
- Tool registry

## 5. Observability Design
- Metrics to track
- Instrumentation approach
- Monitoring strategy

## 6. Deployment Architecture
- Environment configuration
- Deployment options
- Infrastructure requirements

## 7. Testing Strategy
- Unit test approach
- Integration test approach
- Acceptance test approach

## 8. Implementation Phases
- Phase 1: Foundation
- Phase 2: Core features
- etc.

## 9. Risk Mitigation
- Technical risks and solutions
- Timeline risks and mitigations

## 10. Success Metrics
- Technical metrics
- Quality metrics

## 11. Dependencies
- External dependencies
- Python/package dependencies

## 12. Future Enhancements
- Phase 2 features
- Phase 3 features
```

**When to Create:**
- After requirements approved
- Before implementation starts

**When to Update:**
- Architecture changes
- Technology stack changes
- Data models evolve
- New tools/APIs added

**Approval Required:** ✅ Yes (technical lead, architects)

---

### Document 3: implementation.md (Execution Layer)

**Purpose:** Document what was actually built and current state

**Audience:** Operations, QA, developers, stakeholders

**Contents:**
```markdown
# [Feature Name] - Implementation Report

## 1. Implementation Overview
- Executive summary
- Key achievements
- Current status

## 2. Component Implementation
- Backend layer (with test results)
- Tools layer (with test results)
- Agent layer (with test results)
- Observability layer (with test results)

## 3. Testing & Validation
- Component tests table
- Integration tests table
- End-to-end test results

## 4. Architecture Migration (if applicable)
- What changed
- Migration impact
- Before vs after comparison

## 5. Configuration & Deployment
- Environment configuration
- Dependencies installed
- Runtime commands

## 6. Performance Metrics
- Code metrics (lines of code, etc.)
- Efficiency gains
- Resource requirements

## 7. Known Limitations & Future Work
- Current limitations
- Planned enhancements

## 8. Lessons Learned
- What went well
- Challenges overcome
- Best practices identified

## 9. Deployment Readiness
- Checklist of completion
- Production requirements
- Blockers (if any)

## 10. Conclusion
- Summary of achievement
- Current state
- Next steps
```

**When to Create:**
- After implementation complete
- When testing is done

**When to Update:**
- After implementing features
- After completing test phases
- When metrics change
- After deployments
- When learning lessons

**Approval Required:** ⚠️ Optional (informational)

---

## Creating a New Specification

### Step 1: Create Spec Folder

```bash
mkdir -p docs/specs/feature-name
cd docs/specs/feature-name
```

### Step 2: Create Core Files

```bash
touch requirements.md
touch plan.md
touch implementation.md
```

### Step 3: Write Requirements

1. **Start with requirements.md**
   - Define the problem
   - List functional requirements
   - Define user stories
   - Set success criteria

2. **Get stakeholder approval**
   - Review with product owner
   - Review with business stakeholders
   - Finalize requirements

### Step 4: Write Plan

1. **Design the solution in plan.md**
   - Design architecture
   - Define data models
   - Specify APIs/tools
   - Plan testing strategy

2. **Get technical approval**
   - Review with technical lead
   - Review with architects
   - Finalize technical plan

3. **Create ADR if needed**
   - For major architectural decisions
   - Document in `docs/adr/`

### Step 5: Implement

1. **Build according to plan**
   - Follow technical design
   - Implement features
   - Write tests

2. **Test thoroughly**
   - Unit tests
   - Integration tests
   - Acceptance tests

### Step 6: Document Implementation

1. **Write implementation.md**
   - Document what was built
   - Record test results
   - Note metrics
   - Document lessons learned

2. **Update indexes**
   - Add to `docs/README.md`
   - Add to main `README.md`
   - Update `CLAUDE.md` if needed

### Step 7: Update Documentation Index

Update `docs/README.md` to include your new specification:

```markdown
#### [Feature Name](specs/feature-name/)
**Status:** [Proposed/Approved/Implemented]
**Version:** 1.0
**Last Updated:** YYYY-MM-DD

**Documents:**
- [Requirements](specs/feature-name/requirements.md) - Business requirements
- [Plan](specs/feature-name/plan.md) - Technical design
- [Implementation](specs/feature-name/implementation.md) - Current state
```

## Workflow Examples

### Example 1: Adding a New Feature

**Scenario:** Add email notification capability to receipt chaser

```bash
# 1. Create spec folder
mkdir -p docs/specs/email-notifications

# 2. Write requirements
vim docs/specs/email-notifications/requirements.md
# Define: What email notifications do we need?
# User stories: As a user, I want to receive email reminders...
# Success: Email delivery rate > 95%

# 3. Get approval on requirements
# (Review with stakeholders)

# 4. Write technical plan
vim docs/specs/email-notifications/plan.md
# Design: Use SendGrid API
# Data model: EmailNotification model
# Tool: send_email_reminder()
# Testing: Mock SendGrid in tests

# 5. Create ADR for email provider choice
vim docs/adr/002-email-provider-selection.md
# Why SendGrid vs AWS SES vs Mailgun

# 6. Implement
# Write code in src/notifications/

# 7. Test
pytest tests/test_notifications.py

# 8. Document implementation
vim docs/specs/email-notifications/implementation.md
# Document: What was built, test results, metrics

# 9. Update indexes
# Add to docs/README.md
# Add to main README.md
```

### Example 2: Modifying Existing Feature

**Scenario:** Add filtering by date to transaction queries

```bash
# 1. Check if requirements change
cat docs/specs/receipt-chaser-agent/requirements.md
# Decision: Yes, this is a new functional requirement

# 2. Update requirements
vim docs/specs/receipt-chaser-agent/requirements.md
# Add FR-7: Date filtering capability
# Add US-8: Filter transactions by date range

# 3. Check if plan changes
cat docs/specs/receipt-chaser-agent/plan.md
# Decision: Yes, need to update tool specification

# 4. Update plan
vim docs/specs/receipt-chaser-agent/plan.md
# Update: get_transactions_without_receipts() signature
# Add: start_date and end_date parameters

# 5. Implement changes
vim src/agent/tools.py
# Modify get_transactions_without_receipts()

# 6. Test
adk run src.agent
# Test: "Show me transactions from last week without receipts"

# 7. Update implementation doc
vim docs/specs/receipt-chaser-agent/implementation.md
# Section 2.2: Document new tool parameter
# Section 3: Add test results
# Update metrics
```

## Document Evolution

### Version Control

Each document should track versions:

```markdown
**Version:** 1.2
**Change History:**
- 1.0 (2026-01-29): Initial version
- 1.1 (2026-02-01): Added FR-7 for date filtering
- 1.2 (2026-02-05): Updated success criteria
```

### Status Tracking

Documents move through states:

**Requirements:**
- Draft → Review → Approved → Implemented

**Plan:**
- Draft → Review → Approved → Superseded (if changed)

**Implementation:**
- In Progress → Complete → Updated

## Best Practices

### DO ✅

1. **Read before writing**
   - Always read current requirements before planning
   - Always read current plan before implementing

2. **One concern per document**
   - Business concerns → requirements.md
   - Technical concerns → plan.md
   - Execution details → implementation.md

3. **Link documents**
   - Reference requirements from plan
   - Reference plan from implementation
   - Create ADRs for major decisions

4. **Keep documents in sync**
   - Update all three when changes affect multiple layers
   - Note cross-document changes

5. **Use templates**
   - Follow the structure outlined above
   - Maintain consistency across specs

### DON'T ❌

1. **Don't mix concerns**
   - Don't put technical details in requirements
   - Don't put business justification in implementation
   - Don't put future plans in current state

2. **Don't skip approvals**
   - Requirements need stakeholder approval
   - Plans need technical approval
   - Implementation needs validation

3. **Don't leave docs outdated**
   - Update implementation.md after changes
   - Update plan.md if architecture changes
   - Update requirements.md if scope changes

4. **Don't duplicate information**
   - Reference other docs instead of copying
   - Use links to avoid sync issues

## Folder Structure

```
docs/specs/
├── README.md                    # This file (general guide)
├── feature-1/
│   ├── requirements.md          # WHAT to build
│   ├── plan.md                  # HOW to build
│   └── implementation.md        # WHAT was built
├── feature-2/
│   ├── requirements.md
│   ├── plan.md
│   └── implementation.md
└── feature-n/
    ├── requirements.md
    ├── plan.md
    └── implementation.md
```

## Integration with ADRs

When a specification involves a major architectural decision:

1. **Create ADR:** Document the decision in `docs/adr/`
2. **Reference in plan.md:** Link to the ADR
3. **Update ADR index:** Add to `docs/adr/README.md`

**Example:**
```markdown
# In plan.md
### Technology Stack
We chose Google ADK over LangChain for agent orchestration.
See [ADR-001: Google ADK Migration](../../adr/001-google-adk-migration.md) for rationale.
```

## Template Files

Use existing specs as templates:
- **Reference:** `docs/specs/receipt-chaser-agent/`
- **Copy structure** from requirements.md, plan.md, implementation.md
- **Adapt content** to your feature

## Questions?

- Check existing specs: `docs/specs/receipt-chaser-agent/`
- Review ADRs: `docs/adr/`
- See documentation index: `docs/README.md`
- Check project guide: `CLAUDE.md`

---

**Last Updated:** 2026-01-29
**Maintained By:** Development Team
**Standard:** Spec-Driven Development (Requirements → Plan → Implementation)
