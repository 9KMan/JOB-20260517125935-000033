"""AI Enhancement for Reconciliation.
Provides natural language interface + confidence scoring + hallucination mitigation.
"""
from __future__ import annotations
import os, json, logging, time
from dataclasses import dataclass
from typing import Optional

import boto3
from botocore.config import Config as BotoConfig

log = logging.getLogger(__name__)
BOTO_CONFIG = BotoConfig(retries={"max_attempts": 3, "mode": "standard"})


@dataclass
class ReconciliationInsight:
    explanation: str
    confidence: float
    source_facts: list[str]
    recommendation: str
    hallucination_risk: str  # "low" | "medium" | "high"


def call_with_retry(bedrock_client, model_id: str, payload: dict, max_attempts: int = 3) -> dict:
    """Exponential backoff retry wrapper for Bedrock calls."""
    for attempt in range(max_attempts):
        try:
            response = bedrock_client.invoke_model(
                modelId=model_id,
                contentType="application/json",
                accept="application/json",
                body=json.dumps(payload),
            )
            return json.loads(response["body"].read())
        except Exception as e:
            delay = 2 ** attempt
            log.warning(f"Bedrock attempt {attempt + 1} failed: {e}. Retrying in {delay}s...")
            time.sleep(delay)
    raise RuntimeError(f"Bedrock call failed after {max_attempts} attempts")


def explain_discrepancy(discrepancy: dict, historical_context: list[dict]) -> ReconciliationInsight:
    """Use Bedrock to explain a reconciliation discrepancy with confidence scoring."""
    bedrock = boto3.client("bedrock-runtime", config=BOTO_CONFIG)
    model_id = os.environ.get("BEDROCK_MODEL_ID", "anthropic.claude-3-sonnet-20240229-v1:0")

    context_json = json.dumps(historical_context[:10], indent=2)
    prompt = f"""You are a financial reconciliation expert. Given this discrepancy and historical context, explain what likely happened.

Discrepancy:
{json.dumps(discrepancy, indent=2)}

Historical context (last 10 similar cases):
{context_json}

Return JSON with:
- explanation: natural language explanation of the likely cause
- confidence: 0.0-1.0 confidence in this explanation
- source_facts: list of facts from the data that support this explanation
- recommendation: what action should be taken
- hallucination_risk: "low" if explanation is well-supported, "medium" if speculative, "high" if unsupported speculation
"""

    payload = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 1024,
        "messages": [{"role": "user", "content": prompt}],
    }

    response = call_with_retry(bedrock, model_id, payload)
    content = response.get("content", [{}])
    if content and content[0].get("type") == "text":
        result = json.loads(content[0]["text"])
        return ReconciliationInsight(
            explanation=result.get("explanation", ""),
            confidence=result.get("confidence", 0.0),
            source_facts=result.get("source_facts", []),
            recommendation=result.get("recommendation", ""),
            hallucination_risk=result.get("hallucination_risk", "medium"),
        )
    raise ValueError(f"Unexpected Bedrock response structure: {response}")


if __name__ == "__main__":
    test_discrepancy = {
        "transaction_id": "txn_001",
        "plaid_amount": 150.00,
        "internal_amount": 145.00,
        "date": "2026-05-10",
    }
    insight = explain_discrepancy(test_discrepancy, [])
    print(f"Explanation: {insight.explanation}")
    print(f"Confidence: {insight.confidence}")
    print(f"Hallucination risk: {insight.hallucination_risk}")
