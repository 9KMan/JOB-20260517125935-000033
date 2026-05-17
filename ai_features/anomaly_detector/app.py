"""AI Anomaly Detector — uses Bedrock to explain anomalies in context."""
from __future__ import annotations
import os, json, logging

import boto3
from botocore.config import Config as BotoConfig

log = logging.getLogger(__name__)
BOTO_CONFIG = BotoConfig(retries={"max_attempts": 3, "mode": "standard"})


@dataclass
class AnomalyExplanation:
    cause_hypothesis: str
    severity: str  # "low" | "medium" | "high"
    recommended_action: str
    confidence: float
    supporting_evidence: list[str]
    hallucination_risk: str


def explain_anomaly(transaction: dict, similar_anomalies: list[dict]) -> AnomalyExplanation:
    bedrock = boto3.client("bedrock-runtime", config=BOTO_CONFIG)
    model_id = os.environ.get("BEDROCK_MODEL_ID", "anthropic.claude-3-sonnet-20240229-v1:0")

    similar_json = json.dumps(similar_anomalies[:5], indent=2)
    prompt = f"""Given this anomalous transaction and similar historical anomalies, explain what likely caused it.

Transaction:
{json.dumps(transaction, indent=2)}

Similar historical anomalies:
{similar_json}

Return JSON with:
- cause_hypothesis: explanation of likely cause
- severity: "low" | "medium" | "high"
- recommended_action: specific next step
- confidence: 0.0-1.0
- supporting_evidence: facts from the data supporting the hypothesis
- hallucination_risk: "low" | "medium" | "high"
Only state facts present in the provided data."""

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
        return AnomalyExplanation(
            cause_hypothesis=parsed.get("cause_hypothesis", ""),
            severity=parsed.get("severity", "medium"),
            recommended_action=parsed.get("recommended_action", ""),
            confidence=parsed.get("confidence", 0.0),
            supporting_evidence=parsed.get("supporting_evidence", []),
            hallucination_risk=parsed.get("hallucination_risk", "medium"),
        )
    raise ValueError("Unexpected Bedrock response")


if __name__ == "__main__":
    test_txn = {"transaction_id": "txn_001", "amount": 10000, "z_score": 5.2}
    result = explain_anomaly(test_txn, [])
    print(f"Hypothesis: {result.cause_hypothesis}, severity: {result.severity}")
