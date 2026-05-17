# Financial Project Support — AI & Automation Platform

Hands-on AI + automation engineering for financial systems. Debug, automate, integrate.

## Architecture

```
EventBridge (scheduled / triggered)
  ├─ Reconciliation Lambda → Plaid API → S3 discrepancy report
  ├─ Invoice Processing Lambda → S3 → Textract → Bedrock → Accounting system
  ├─ Cash Flow Forecast Lambda → Plaid/Stripe → Bedrock → S3 report
  └─ Anomaly Detection Lambda → statistical detection → SQS alert queue

AI Layer (Bedrock)
  ├─ reconciliation_ai/     — LLM explains discrepancies
  ├─ invoice_parser/        — Structured extraction + hallucination mitigation
  ├─ cashflow_analyzer/    — Trend analysis + risk factors
  └─ anomaly_detector/     — LLM contextualizes anomalies
```

## Patterns

| Pattern | Trigger | Technology |
|---------|---------|------------|
| Reconciliation | EventBridge daily | Plaid, Lambda, SES |
| Invoice Processing | S3 PUT | Textract, Bedrock, SQS |
| Cash Flow Forecast | EventBridge daily | Plaid, Bedrock, S3 |
| Anomaly Detection | EventBridge on txn stream | scikit-learn, SQS |

## Quick Start

```bash
pip install -r requirements.txt
cp automations/*/config.yaml automations/*/config.yaml.local

# Run tests
pytest tests/ -v

# Deploy to AWS
aws cloudformation deploy --template-file deploy/aws/template.yaml --stack-name financial-project-support
```

## Quality Standards
- All Python files: `python3 -m py_compile` clean
- All Lambda functions: timeout/memory/dead-letter configured
- All event-driven automations: idempotent
- Zero hardcoded secrets (AWS Secrets Manager or env vars)
- Tests: happy path + 3 failure modes per module

## AI Production Standards
- Retry with exponential backoff (3 attempts)
- Structured output parsing (pydantic validation)
- Cost logging to CloudWatch
- Hallucination mitigation: confidence scores, fact checks, fallback to "I don't know"
