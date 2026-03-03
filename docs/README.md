# Documentation Index

Welcome to the Receipt Chasing Agent documentation.

## 📋 Documentation Structure

This project follows **spec-driven development** with documentation organized by feature/component.

**📖 New to spec-driven development?** See the **[Specification Guide](specs/README.md)** for a complete tutorial on how to create and maintain specifications.

### Specification-Based Organization

Each feature/component has its own folder under `specs/` containing:
- **requirements.md** - WHAT to build (business needs)
- **plan.md** - HOW to build it (technical design)
- **implementation.md** - WHAT was built (current state)

```
docs/
├── README.md                      # This file
├── specs/
│   ├── README.md                  # Spec-driven development guide
│   └── receipt-chaser-agent/
│       ├── requirements.md        # Business requirements
│       ├── plan.md                # Technical design
│       └── implementation.md      # Implementation status
├── adr/                           # Architecture Decision Records
└── archive/                       # Historical documents
```

## 🎯 Quick Navigation

### For Product Managers
**Goal:** Understand features and requirements
- Start: [Receipt Chaser Requirements](specs/receipt-chaser-agent/requirements.md)
- Focus: User stories, success criteria, scope

### For Developers
**Goal:** Understand architecture and implement features
- Start: [Receipt Chaser Plan](specs/receipt-chaser-agent/plan.md)
- Focus: Architecture, data models, tools, testing

### For Operators/DevOps
**Goal:** Deploy and monitor the system
- Start: [Receipt Chaser Implementation](specs/receipt-chaser-agent/implementation.md)
- Focus: Deployment, metrics, known issues

### For Stakeholders
**Goal:** Get project status and metrics
- Start: [Spec Overview](specs/receipt-chaser-agent/README.md)
- Status: [Implementation Report](specs/receipt-chaser-agent/implementation.md#10-conclusion)

## 📚 Core Documentation

### Active Specifications

#### [Receipt Chaser Agent](specs/receipt-chaser-agent/)
**Status:** ✅ Implemented and Operational
**Version:** 1.0
**Last Updated:** 2026-01-29

**Documents:**
- [Requirements](specs/receipt-chaser-agent/requirements.md) - Business requirements
- [Plan](specs/receipt-chaser-agent/plan.md) - Technical design
- [Implementation](specs/receipt-chaser-agent/implementation.md) - Current state

**Quick Links:**
- [User Stories](specs/receipt-chaser-agent/requirements.md#4-user-stories)
- [Architecture](specs/receipt-chaser-agent/plan.md#1-architecture-overview)
- [Tool Specifications](specs/receipt-chaser-agent/plan.md#3-tool-specifications)
- [Test Results](specs/receipt-chaser-agent/implementation.md#3-testing--validation)

## 🏗️ Architecture Decision Records (ADRs)

ADRs document significant architectural decisions and their rationale.

### [ADR Index](adr/README.md)

**Active ADRs:**
| Number | Title | Status | Date |
|--------|-------|--------|------|
| [001](adr/001-google-adk-migration.md) | Migration from google-genai SDK to Google ADK | Accepted | 2026-01-29 |

### When to Create an ADR

Create an ADR when making decisions about:
- Framework or library changes
- Database technology choices
- Deployment architecture changes
- Major design pattern changes
- Security architecture decisions

See [ADR README](adr/README.md) for template and process.

## 📖 Development Workflow

### Spec-Driven Development Process

```
REQUIREMENTS → PLAN → IMPLEMENTATION → VALIDATION
     ↓           ↓           ↓              ↓
  (WHAT)      (HOW)     (BUILD)        (VERIFY)
```

### Adding a New Feature

1. **Define Requirements**
   - Update or create `requirements.md`
   - Define user stories, acceptance criteria

2. **Design Solution**
   - Update or create `plan.md`
   - Design architecture, data models, APIs

3. **Create ADR (if needed)**
   - Document major architectural decisions
   - Include alternatives considered

4. **Implement**
   - Write code according to plan
   - Follow coding standards

5. **Test**
   - Unit tests, integration tests
   - Acceptance testing

6. **Document Implementation**
   - Update `implementation.md`
   - Record metrics, lessons learned

### Modifying Existing Features

1. **Check Requirements**
   - Does the requirement change?
   - Update if needed

2. **Check Plan**
   - Does the architecture change?
   - Update plan and create ADR if significant

3. **Implement Changes**
   - Modify code

4. **Test Changes**
   - Verify all tests pass

5. **Update Implementation Doc**
   - Record what changed
   - Update metrics

## 📁 Directory Structure

```
docs/
├── README.md                         # This file
├── specs/                            # Feature specifications
│   └── receipt-chaser-agent/
│       ├── README.md                 # Spec overview
│       ├── requirements.md           # WHAT to build
│       ├── plan.md                   # HOW to build
│       └── implementation.md         # WHAT was built
├── adr/                              # Architecture decisions
│   ├── README.md                     # ADR index
│   └── 001-google-adk-migration.md   # Individual ADRs
└── archive/                          # Historical documents
    ├── README.md                     # Archive index
    ├── ADK_MIGRATION_STATUS.md       # Old migration doc
    ├── IMPLEMENTATION_SUMMARY.md     # Old summary
    ├── TEST_REPORT.md                # Old test report
    ├── plan_001.md                   # Original plan
    └── plan_vs_implementation.md     # Old comparison
```

## 🔍 Finding Information

### By Role

**Product Manager:**
- Requirements: `specs/*/requirements.md`
- User Stories: Search "User Stories" in requirements
- Success Criteria: Search "Success Criteria"

**Developer:**
- Architecture: `specs/*/plan.md`
- API Specs: Search "Signatures" or "Tool Specifications"
- Data Models: Search "Data Model Design"

**DevOps Engineer:**
- Deployment: `specs/*/implementation.md`
- Configuration: `specs/*/plan.md` → Deployment Architecture
- Monitoring: Search "Observability" or "Metrics"

**QA Engineer:**
- Test Strategy: `specs/*/plan.md` → Testing Strategy
- Test Results: `specs/*/implementation.md` → Testing
- Acceptance Criteria: `specs/*/requirements.md`

### By Topic

| Topic | Location |
|-------|----------|
| Business Requirements | `specs/*/requirements.md` |
| Technical Design | `specs/*/plan.md` |
| Implementation Status | `specs/*/implementation.md` |
| Architecture Decisions | `adr/*.md` |
| Deployment Guide | `specs/*/implementation.md` → Deployment |
| API Reference | `specs/*/plan.md` → Tool Specifications |
| Test Results | `specs/*/implementation.md` → Testing |

## 📝 Document Status

| Document Type | Current | Outdated | Archived |
|---------------|---------|----------|----------|
| Requirements | ✅ Up-to-date | - | - |
| Plans | ✅ Up-to-date | - | - |
| Implementation | ✅ Up-to-date | - | - |
| ADRs | ✅ 1 Active | - | - |
| Archive | - | - | ✅ 5 Documents |

## 🤝 Contributing to Documentation

### Creating New Specifications

When adding a new feature or component:

1. **Create Spec Folder**
   ```bash
   mkdir -p docs/specs/feature-name
   ```

2. **Create Three Core Files**
   ```bash
   touch docs/specs/feature-name/requirements.md
   touch docs/specs/feature-name/plan.md
   touch docs/specs/feature-name/implementation.md
   touch docs/specs/feature-name/README.md
   ```

3. **Follow Templates**
   - Use existing specs as templates
   - Maintain consistent structure
   - Link related documents

4. **Update Indexes**
   - Add to this README
   - Link from main project README
   - Update CLAUDE.md if needed

### Updating Existing Documentation

1. **Read Current Version First**
2. **Make Changes**
3. **Update Version/Date**
4. **Note Changes in "Change History"**
5. **Update Related Documents** (if needed)

### Documentation Standards

- **Version Numbers:** Semantic versioning (1.0, 1.1, 2.0)
- **Dates:** YYYY-MM-DD format
- **Status Tags:** Proposed, Approved, Implemented, Deprecated
- **Links:** Use relative paths
- **Code Blocks:** Include language hints

## 🔗 External Links

- [Google ADK Documentation](https://google.github.io/adk-docs/)
- [Vertex AI Documentation](https://cloud.google.com/vertex-ai/docs)
- [Datadog LLM Observability](https://docs.datadoghq.com/llm_observability/)
- [Pydantic Documentation](https://docs.pydantic.dev/)

## 📞 Support

For documentation questions:
1. Check this README first
2. Review relevant spec folder
3. Check related ADRs for context
4. Review archived documents if historical info needed

---

**Maintained by:** Development Team
**Last Updated:** 2026-01-29
**Documentation Standard:** Spec-Driven Development (Requirements → Plan → Implementation)
