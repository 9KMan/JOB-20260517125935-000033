# SPEC: Senior Full Stack AI & Automation Engineer – Financial Project Support

## 1. Project Overview

**Client:** Financial Project Support (one-time engagement)
**Goal:** Hands-on AI + automation engineering for an existing financial system — debugging, workflow automation, AI/ML feature integration, and production reliability.
**Engagement:** <30 hrs/week, <1 month, $30-$50/hr, one-time project

---

## 2. Work Modes

Given the hands-on troubleshooting + implementation nature, the engagement operates in two modes:

### Mode A: Debug & Fix
When the client surfaces an issue (bug, performance problem, reliability gap):
1. Reproduce the issue in a staging environment
2. Root-cause analysis (log review, trace analysis, code review)
3. Fix with tests
4. Deploy and verify

### Mode B: Build & Automate
When the client identifies a workflow to automate or AI feature to add:
1. Scope definition: what does "done" look like?
2. Architecture design (keep it simple — this is a one-time project)
3. Implementation (Python + AWS, per mandatory skills)
4. Integration testing
5. Handoff documentation

---

## 3. Tech Stack

| Layer | Technology |
|-------|------------|
| Language | Python (primary), Node.js (secondary) |
| Cloud | AWS (Lambda, S3, Step Functions, EventBridge, Bedrock) |
| Orchestration | Automation scripts, event-driven pipelines |
| AI/ML | AWS Bedrock (LLM), RAG pipelines, LangChain (if needed) |
| Financial APIs | Plaid (transactions), Stripe (payments), or client-specific |
| Monitoring | CloudWatch, Sentry, custom alerting |

---

## 4. Deliverable Structure

### 4.1 Issue Resolution Pack
For each bug/issue fixed:
- `docs/issues/<issue-id>/description.md` — What was the problem
- `docs/issues/<issue-id>/root-cause.md` — How it was diagnosed
- `docs/issues/<issue-id>/fix.md` — What was changed and why
- `tests/test_<issue_id>.py` — Regression test

### 4.2 Automation Deliverables
For each automated workflow:
- `automations/<workflow-name>/` — Python script/module
  - `main.py` — Entry point
  - `config.yaml` — Configuration (secrets via env vars, not hardcoded)
  - `README.md` — How to run, what it does, dependencies
- `tests/test_<workflow_name>.py` — Unit + integration tests
- `deploy/aws/` — SAM/CloudFormation for any AWS resources

### 4.3 AI/ML Feature Pack
For each AI feature:
- `ai_features/<feature-name>/`
  - `app.py` — Core logic (LLM call, RAG pipeline, etc.)
  - `prompts/` — System + user prompt templates
  - `embeddings/` — Embedding pipeline if needed
  - `tests/` — Output quality tests, hallucination checks
- Lambda deployment via `deploy/`

### 4.4 Production Readiness
- All scripts: `python3 -m py_compile` clean
- All Lambda functions: timeout + memory + dead-letter configured
- All event-driven: idempotent (can run twice safely)
- Secrets: via AWS Secrets Manager or environment variables, never in code

---

## 5. Financial Workflow Patterns

The AI/automation work likely centers on one or more of these patterns:

### Pattern 1: Reconciliation Automation
```
Data source (bank transactions) → Lambda trigger (scheduled or EventBridge)
→ Plaid API fetch → Transform/categorize → Compare against internal records
→ Discrepancy report (email/Slack) or auto-adjustment
```

### Pattern 2: Invoice Processing Pipeline
```
Email/webhook trigger → Parse attachment (PDF/image) → LLM extract fields
→ Validate against expected schema → Insert to accounting system
→ Notify on exceptions
```

### Pattern 3: Cash Flow Forecasting
```
Scheduled trigger (daily) → Pull current balances (Plaid/Stripe)
→ Pull outstanding invoices (accounting API) → LLM analysis
→ Forecast report (S3 → SES or Slack)
```

### Pattern 4: Anomaly Detection
```
EventBridge rule on transaction stream → Lambda
→ Statistical anomaly detection (z-score or Isolation Forest via scikit-learn)
→ Alert if anomaly score > threshold
```

---

## 6. AI Integration Standards

All AI features must follow these production standards:

1. **LLM calls are never fire-and-forget** — all calls have:
   - Retry with exponential backoff (3 attempts)
   - Timeout (30s default)
   - Structured output parsing (pydantic validation)
   - Cost logging (tokens used → CloudWatch)

2. **RAG pipelines include:**
   - Chunk size documentation (why that size)
   - Retrieval eval (hit rate on test queries)
   - Re-ranking if >5 retrieved docs

3. **Hallucination mitigation:**
   - Factual claims in responses checked against source documents
   - Confidence scores on structured outputs
   - Fallback to "I don't know" rather than fabricate

4. **AWS Bedrock usage:**
   - Claude or Llama for reasoning (based on task complexity)
   - Titan for embeddings (if needed)
   - SDK: boto3 bedrock-agent-runtime or direct API

---

## 7. Communication & Handoff

**Weekly cadence (<1 month project):**
- Monday: Status update (what done, what's next, blockers)
- Thursday: Demo of working features (screen share, <15 min)
- End: Final handoff package

**Handoff package must include:**
- All code + tests
- AWS resource inventory (what was created/modified)
- Runbooks for each automation (how to trigger, monitor, troubleshoot)
- Cost estimate for AWS resources used

---

## 8. Out of Scope

- Full system redesign or re-architecture
- Mobile app development
- Ongoing maintenance contracts (this is a one-time project)
- Data entry or manual processing work

---

## 9. Quality Standards

- Zero hardcoded credentials (AWS Secrets Manager or env vars)
- All Python files pass `flake8` / `black --check`
- All Lambda functions have CloudWatch alarms on error rate
- All event-driven automations are idempotent
- Tests cover happy path + top 3 failure modes per module
