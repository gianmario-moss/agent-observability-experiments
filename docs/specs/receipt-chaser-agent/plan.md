# Receipt Chasing Agent - Technical Plan

**Version:** 1.0
**Date:** 2026-01-29
**Status:** Approved
**Related:** [requirements.md](requirements.md)

## 1. Architecture Overview

### 1.1 System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     User Interface Layer                     │
│              (ADK CLI / ADK Web UI)                         │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                   Agent Layer (ADK)                         │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Receipt Chaser Agent                                │  │
│  │  - Gemini 2.5 Flash Model                           │  │
│  │  - System Instruction                                │  │
│  │  - Tool Registry                                     │  │
│  │  - Conversation Management (ADK)                     │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                    Tools Layer                              │
│  ┌──────────────────┐  ┌──────────────────┐               │
│  │ List Missing     │  │ Get Transaction  │               │
│  │ Receipts         │  │ Details          │               │
│  └──────────────────┘  └──────────────────┘               │
│  ┌──────────────────┐  ┌──────────────────┐               │
│  │ Upload Receipt   │  │ Account Summary  │               │
│  └──────────────────┘  └──────────────────┘               │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                  Backend Layer                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Mock Database (In-Memory)                           │  │
│  │  - Transactions                                      │  │
│  │  - Receipts                                          │  │
│  │  - Pydantic Models                                   │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘

        ┌──────────────────────────────────────┐
        │  Cross-Cutting Concerns              │
        │  ┌────────────────────────────────┐  │
        │  │  Observability (Datadog)       │  │
        │  │  - Agent Runs                  │  │
        │  │  - Tool Calls                  │  │
        │  │  - LLM Interactions            │  │
        │  │  - Token Usage                 │  │
        │  └────────────────────────────────┘  │
        └──────────────────────────────────────┘
```

### 1.2 Technology Stack

| Layer | Technology | Version | Justification |
|-------|-----------|---------|---------------|
| Agent Framework | Google ADK | 1.23.0+ | Native Google support, auto function calling |
| LLM Provider | Vertex AI | Latest | Enterprise support, better SLAs |
| LLM Model | Gemini 2.5 Flash | Latest | Fast, cost-effective, function calling |
| Observability | Datadog LLMObs | 4.3.1+ | Enterprise monitoring, LLM-specific features |
| Data Validation | Pydantic | 2.0+ | Type safety, automatic validation |
| Runtime | Python | 3.10+ | ADK requirement, team expertise |

## 2. Data Model Design

### 2.1 Core Models

#### Transaction Model
```python
class Transaction(BaseModel):
    """Represents a credit card transaction."""

    id: str                    # Format: "txn_XXX"
    amount: float              # Decimal amount in USD
    merchant: str              # Merchant name
    date: datetime             # Transaction date/time
    category: str              # Expense category
    status: TransactionStatus  # Current status enum
    receipt_id: Optional[str]  # Linked receipt ID (if exists)
```

**Design Decisions:**
- `id`: String for flexibility (supports prefixes)
- `amount`: Float for simplicity (Decimal for production)
- `date`: datetime for timezone support
- `status`: Enum for type safety

#### Receipt Model
```python
class Receipt(BaseModel):
    """Represents an uploaded receipt."""

    id: str                # Format: "rcpt_XXX"
    transaction_id: str    # Back-reference to transaction
    upload_date: datetime  # When uploaded
    file_url: str          # Receipt file location/URL
    verified: bool         # Verification status
```

**Design Decisions:**
- Separate model for receipts (1:1 with transactions)
- `verified`: Boolean for simple approval workflow
- `file_url`: String to support mock/future S3 URLs

#### TransactionStatus Enum
```python
class TransactionStatus(str, Enum):
    """Transaction lifecycle states."""

    PENDING_RECEIPT = "pending_receipt"      # Needs receipt
    RECEIPT_UPLOADED = "receipt_uploaded"    # Submitted
    VERIFIED = "verified"                    # Approved
```

**Design Decisions:**
- String enum for JSON serialization
- Three states: pending → uploaded → verified
- Future: Add REJECTED, EXPIRED states

### 2.2 Database Design

#### Mock Database Implementation
```python
class MockDatabase:
    """In-memory database for POC."""

    def __init__(self):
        self.transactions: Dict[str, Transaction] = {}
        self.receipts: Dict[str, Receipt] = {}
        self._initialize_sample_data()
```

**Rationale:**
- In-memory for POC (no external dependencies)
- Dictionary storage for O(1) lookups
- Sample data pre-loaded for testing

**Future Migration Path:**
- PostgreSQL for production
- Redis for caching
- Cloud Datastore for serverless

## 3. Tool Specifications

### 3.1 Tool Design Principles

1. **Simple Functions:** Plain Python functions, not classes
2. **Docstrings:** ADK uses docstrings for descriptions
3. **Type Hints:** Enable automatic parameter schema generation
4. **JSON Returns:** Structured data for LLM consumption
5. **Error Handling:** Graceful failures with helpful messages

### 3.2 Tool Implementations

#### Tool 1: get_transactions_without_receipts

**Signature:**
```python
def get_transactions_without_receipts(user_id: str) -> Dict
```

**Purpose:** List all transactions needing receipts

**Parameters:**
- `user_id` (str): User identifier

**Returns:**
```json
{
  "count": 5,
  "transactions": [
    {
      "id": "txn_001",
      "merchant": "Starbucks",
      "amount": "$45.50",
      "date": "2026-01-15",
      "category": "Food & Drink"
    }
  ]
}
```

**Implementation:**
```python
db = get_database_instance()
transactions = db.get_transactions_without_receipts(user_id)
return format_transaction_list(transactions)
```

#### Tool 2: get_transaction

**Signature:**
```python
def get_transaction(transaction_id: str) -> Dict
```

**Purpose:** Get detailed transaction information

**Returns:**
```json
{
  "status": "success",
  "transaction": {
    "id": "txn_001",
    "merchant": "Starbucks",
    "amount": "$45.50",
    "date": "2026-01-15",
    "category": "Food & Drink",
    "status": "pending_receipt",
    "receipt_id": null
  }
}
```

#### Tool 3: upload_receipt

**Signature:**
```python
def upload_receipt(
    transaction_id: str,
    file_url: str = "simulated_receipt.pdf"
) -> Dict
```

**Purpose:** Simulate receipt upload and linking

**Parameters:**
- `transaction_id` (str): Transaction to attach receipt to
- `file_url` (str, optional): Receipt file URL

**Returns:**
```json
{
  "status": "success",
  "message": "Receipt uploaded successfully",
  "receipt_id": "rcpt_006"
}
```

#### Tool 4: get_account_summary

**Signature:**
```python
def get_account_summary(user_id: str) -> Dict
```

**Purpose:** Provide account overview and compliance metrics

**Returns:**
```json
{
  "total_transactions": 10,
  "pending_receipts": 5,
  "uploaded_receipts": 2,
  "verified_receipts": 3,
  "total_pending_amount": "$533.75",
  "compliance_rate": "30.0%"
}
```

## 4. Agent Configuration

### 4.1 ADK Agent Setup

```python
from google.adk.agents import Agent

root_agent = Agent(
    name="receipt_chaser",
    model="gemini-2.5-flash",
    description="Receipt chasing assistant for expense management",
    instruction=SYSTEM_INSTRUCTION,
    tools=[
        get_transactions_without_receipts,
        get_transaction,
        upload_receipt,
        get_account_summary
    ],
)
```

**Configuration Decisions:**
- **Model:** gemini-2.5-flash (fast, cost-effective)
- **Tools:** 4 tools (minimal viable set)
- **Temperature:** Default 0.7 (balanced creativity/consistency)

### 4.2 System Instruction

**Design Principles:**
- Professional, friendly tone
- Clear responsibility definition
- Explicit tool usage guidance
- Emphasis on helpfulness

**Key Sections:**
1. Role definition
2. Primary responsibilities
3. Key guidelines
4. Tool descriptions
5. Behavioral expectations

(See implementation for full text)

## 5. Observability Design

### 5.1 Datadog Integration

```python
from ddtrace.llmobs import LLMObs

LLMObs.enable(
    ml_app="receipt-chaser-agent",
    api_key=os.getenv("DD_API_KEY"),
    site=os.getenv("DD_SITE"),
    agentless_enabled=True,
    integrations_enabled=True,
)
```

**Automatic Instrumentation:**
- Agent runs (via ADK)
- Tool invocations
- LLM API calls
- Token usage and costs

**Custom Annotations:**
```python
LLMObs.annotate(
    span=current_span,
    parameters={"user_id": user_id},
    metadata={"scenario": "proactive_chase"},
)
```

### 5.2 Metrics to Track

| Metric | Type | Purpose |
|--------|------|---------|
| Agent runs | Counter | Usage tracking |
| Tool calls | Counter | Tool popularity |
| Response time | Histogram | Performance |
| Token usage | Counter | Cost tracking |
| Error rate | Gauge | Quality monitoring |
| Conversation length | Histogram | UX analysis |

### 5.3 Langfuse Integration

**Alternative:** Langfuse provides OpenTelemetry-based observability as an alternative to Datadog.

**Instrumentation:**
```python
from openinference.instrumentation.google_adk import GoogleADKInstrumentor
from langfuse import get_client

# Auto-instrument Google ADK
GoogleADKInstrumentor().instrument()

# Verify authentication
langfuse = get_client()
if langfuse.auth_check():
    print("Langfuse observability enabled")
```

**Configuration:**
```bash
LANGFUSE_ENABLED=1
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_BASE_URL=https://cloud.langfuse.com
```

**Automatic Tracing:**
- All ADK interactions (agent runs, tool calls)
- Model completions
- Agent events
- Tool invocations
- No manual span creation required

**Benefits:**
- Automatic tracing (no manual spans required)
- OpenTelemetry standard protocol
- Self-hosted option available
- UI for trace exploration and analytics
- Compatible with `@observe()` decorator for custom annotations

**Provider Selection:**
- Datadog has priority if both `DD_LLMOBS_ENABLED=1` and `LANGFUSE_ENABLED=1`
- Set `DD_LLMOBS_ENABLED=0` to use Langfuse exclusively
- Both providers use the same backend data layer

## 6. Deployment Architecture

### 6.1 Environment Configuration

```bash
# Vertex AI Backend
GOOGLE_GENAI_USE_VERTEXAI=TRUE
GOOGLE_CLOUD_PROJECT=vanta-staging
GOOGLE_CLOUD_LOCATION=europe-west3

# Model Selection
ADK_MODEL=gemini-2.5-flash

# Datadog (Optional)
DD_LLMOBS_ENABLED=1
DD_API_KEY=<key>
DD_SITE=datadoghq.eu
```

### 6.2 Deployment Options

#### Option 1: Local Development
```bash
adk run src.agent          # CLI mode
adk web --port 8000       # Web UI mode
```

**Use Case:** Development, testing, demos

#### Option 2: Cloud Run (Future)
```yaml
service: receipt-chaser-agent
runtime: python3.10
env_variables:
  GOOGLE_GENAI_USE_VERTEXAI: "TRUE"
  GOOGLE_CLOUD_PROJECT: "vanta-staging"
```

**Use Case:** Production deployment

#### Option 3: Container (Future)
```dockerfile
FROM python:3.10-slim
COPY . /app
RUN pip install -r requirements.txt
CMD ["adk", "api_server", "src.agent"]
```

**Use Case:** Kubernetes deployment

## 7. Testing Strategy

### 7.1 Unit Tests

**Backend:**
- ✅ Transaction model validation
- ✅ Receipt model validation
- ✅ Database CRUD operations

**Tools:**
- ✅ Each tool returns correct format
- ✅ Error handling for invalid inputs
- ✅ Edge cases (empty data, etc.)

### 7.2 Integration Tests

**Agent:**
- ✅ Agent initializes correctly
- ✅ Tools registered properly
- ✅ Environment configuration valid

**End-to-End:**
- ✅ Query missing receipts
- ✅ Get transaction details
- ✅ Upload receipt workflow
- ✅ Check account status

### 7.3 Acceptance Tests

**Scenarios:**
1. Proactive chase (agent initiates)
2. User query (reactive mode)
3. Account status check
4. Receipt upload workflow

(See requirements.md for full scenarios)

## 8. Implementation Phases

### Phase 1: Foundation ✅
**Duration:** 2 days

- [x] Setup project structure
- [x] Implement data models
- [x] Create mock database
- [x] Add sample data

### Phase 2: Tools ✅
**Duration:** 2 days

- [x] Implement 4 core tools
- [x] Add error handling
- [x] Write docstrings
- [x] Test tool outputs

### Phase 3: Agent ✅
**Duration:** 2 days

- [x] Configure ADK agent
- [x] Write system instruction
- [x] Register tools
- [x] Test conversation flow

### Phase 4: Observability ✅
**Duration:** 1 day

- [x] Integrate Datadog LLMObs
- [x] Configure environment variables
- [x] Test instrumentation

### Phase 5: Testing ✅
**Duration:** 2 days

- [x] Component tests
- [x] Integration tests
- [x] Interactive testing
- [x] Documentation

## 9. Risk Mitigation

### 9.1 Technical Risks

| Risk | Mitigation |
|------|------------|
| ADK API complexity | Use CLI tools, not manual Runner setup |
| Model unavailability | Implement retry logic, fallback messages |
| Slow responses | Use faster models, set timeouts |
| Cost overruns | Monitor token usage, set budgets |

### 9.2 Timeline Risks

| Risk | Mitigation |
|------|------------|
| ADK learning curve | Study examples first, use CLI |
| Vertex AI setup issues | Verify access early |
| Scope creep | Strict adherence to requirements |

## 10. Success Metrics

### 10.1 Technical Metrics

- ✅ All tools functional
- ✅ Response time < 3 seconds
- ✅ Zero data corruption
- ✅ 100% tool accuracy

### 10.2 Quality Metrics

- ✅ Code coverage > 80%
- ✅ All acceptance tests pass
- ✅ Documentation complete
- ✅ Clean code review

## 11. Dependencies

### 11.1 External Dependencies

- Google Cloud Platform access
- Vertex AI API enabled
- Datadog account (optional)
- gcloud CLI authenticated

### 11.2 Python Dependencies

```
google-adk>=1.0.0
ddtrace>=2.18.0
pydantic>=2.0.0
python-dotenv>=1.0.0
pytest>=8.0.0
```

## 12. Future Enhancements

### 12.1 Phase 2 Features
- Persistent database (PostgreSQL)
- User authentication
- Email notifications
- Receipt OCR integration

### 12.2 Phase 3 Features
- Mobile app
- Accounting system integration
- Multi-language support
- Advanced policy enforcement

---

**Approval:**
- Technical Lead: ✅ Approved
- Architecture Review: ✅ Approved
- Date: 2026-01-29

**Change History:**
- 1.0 (2026-01-29): Initial technical plan approved

**Related Documents:**
- [Requirements](requirements.md)
- [Implementation](implementation.md)
- [ADR-001: Google ADK Migration](../../adr/001-google-adk-migration.md)
