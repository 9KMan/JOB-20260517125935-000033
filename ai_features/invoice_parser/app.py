"""AI Invoice Parser with structured output validation + hallucination mitigation."""
from __future__ import annotations
import os, json, logging, re
from dataclasses import dataclass, field
from typing import Optional

import boto3
from botocore.config import Config as BotoConfig

log = logging.getLogger(__name__)
BOTO_CONFIG = BotoConfig(retries={"max_attempts": 3, "mode": "standard"})


@dataclass
class ParsedInvoice:
    vendor_name: str | None
    invoice_number: str | None
    invoice_date: str | None
    amount: float | None
    currency: str
    line_items: list[dict] = field(default_factory=list)
    confidence: float = 0.0
    warnings: list[str] = field(default_factory=list)
    hallucination_risk: str = "low"


def validate_fields(data: dict) -> tuple[bool, list[str]]:
    errors = []
    if not data.get("vendor_name"):
        errors.append("vendor_name missing")
    if not data.get("invoice_number"):
        errors.append("invoice_number missing")
    if data.get("amount") is not None and data["amount"] < 0:
        errors.append("amount negative")
    if data.get("invoice_date") and not re.match(r"\d{4}-\d{2}-\d{2}", str(data["invoice_date"])):
        errors.append(f"invalid date format: {data['invoice_date']}")
    return len(errors) == 0, errors


def parse_invoice(raw_text: str, prompt_template: str) -> ParsedInvoice:
    bedrock = boto3.client("bedrock-runtime", config=BOTO_CONFIG)
    model_id = os.environ.get("BEDROCK_MODEL_ID", "anthropic.claude-3-sonnet-20240229-v1:0")

    prompt = prompt_template.format(text=raw_text)

    for attempt in range(3):
        try:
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
                is_valid, errors = validate_fields(parsed)
                confidence = parsed.get("confidence", 0.0)
                risk = "high" if not is_valid or confidence < 0.7 else "low"
                warnings = errors if not is_valid else []
                return ParsedInvoice(
                    vendor_name=parsed.get("vendor_name"),
                    invoice_number=parsed.get("invoice_number"),
                    invoice_date=parsed.get("invoice_date"),
                    amount=parsed.get("amount"),
                    currency=parsed.get("currency", "USD"),
                    line_items=parsed.get("line_items", []),
                    confidence=confidence,
                    warnings=warnings,
                    hallucination_risk=risk,
                )
        except Exception as e:
            delay = 2 ** attempt
            log.warning(f"Parse attempt {attempt+1} failed: {e}. Retrying in {delay}s...")
            import time
            time.sleep(delay)
    raise RuntimeError("Invoice parsing failed after 3 attempts")


if __name__ == "__main__":
    with open("../automations/invoice_processing/prompts/invoice_extraction.txt") as f:
        template = f.read()
    sample = "Invoice #12345 from Acme Corp dated 2026-05-01 for $1500.00 USD."
    result = parse_invoice(sample, template)
    print(f"Parsed: vendor={result.vendor_name}, amount={result.amount}")
