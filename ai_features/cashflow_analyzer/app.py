"""AI Cash Flow Analyzer using Bedrock with structured output."""
from __future__ import annotations
import os, json, logging
from dataclasses import dataclass, asdict

import boto3
from botocore.config import Config as BotoConfig

log = logging.getLogger(__name__)
BOTO_CONFIG = BotoConfig(retries={"max_attempts": 3, "mode": "standard"})


@dataclass
class CashFlowAnalysis:
    short_term_trend: str
    medium_term_trend: str
    risk_factors: list[str]
    opportunities: list[str]
    confidence: float
    hallucination_risk: str


def analyze_cashflow(balances: list[dict], transactions: list[dict], invoices: list[dict]) -> CashFlowAnalysis:
    bedrock = boto3.client("bedrock-runtime", config=BOTO_CONFIG)
    model_id = os.environ.get("BEDROCK_MODEL_ID", "anthropic.claude-3-sonnet-20240229-v1:0")

    prompt = f"""Analyze this cash position data and provide a structured cash flow assessment.

Balances:
{json.dumps(balances, indent=2)}

Recent transactions:
{json.dumps(transactions[:20], indent=2)}

Outstanding invoices:
{json.dumps(invoices, indent=2)}

Return JSON with:
- short_term_trend: "improving" | "stable" | "declining"
- medium_term_trend: "improving" | "stable" | "declining"
- risk_factors: list of specific risks identified
- opportunities: list of specific opportunities
- confidence: 0.0-1.0
- hallucination_risk: "low" | "medium" | "high"
Only use facts present in the data. Do not speculate."""

    response = bedrock.invoke_model(
        modelId=model_id,
        contentType="application/json",
        accept="application/json",
        body=json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 1024,
            "messages": [{"role": "user", "content": prompt}],
        }),
    )
    result = json.loads(response["body"].read())
    content = result.get("content", [{}])
    if content and content[0].get("type") == "text":
        parsed = json.loads(content[0]["text"])
        return CashFlowAnalysis(
            short_term_trend=parsed.get("short_term_trend", "unknown"),
            medium_term_trend=parsed.get("medium_term_trend", "unknown"),
            risk_factors=parsed.get("risk_factors", []),
            opportunities=parsed.get("opportunities", []),
            confidence=parsed.get("confidence", 0.0),
            hallucination_risk=parsed.get("hallucination_risk", "medium"),
        )
    raise ValueError("Unexpected Bedrock response")


if __name__ == "__main__":
    test_balances = [{"account_id": "acc_1", "balance": 50000, "currency": "USD"}]
    test_txns = [{"id": "t1", "amount": 1000, "date": "2026-05-01"}]
    result = analyze_cashflow(test_balances, test_txns, [])
    print(f"Trend: {result.short_term_trend}, confidence: {result.confidence}")
