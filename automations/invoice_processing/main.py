"""Invoice Processing Pipeline.
Email/webhook trigger → Parse PDF attachment → Bedrock LLM extract → Validate → Insert to accounting system.
"""
from __future__ import annotations
import os, json, logging, base64, re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

import boto3
from botocore.config import Config as BotoConfig

log = logging.getLogger(__name__)
log.setLevel(logging.INFO)

BOTO_CONFIG = BotoConfig(retries={"max_attempts": 3, "mode": "standard"})


@dataclass
class ExtractedInvoice:
    vendor_name: str
    invoice_number: str
    invoice_date: str
    amount: float
    currency: str
    line_items: list[dict]
    raw_text: str
    confidence: float


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extract text from PDF using Textract or PDF.plumber."""
    # Option 1: AWS Textract
    textract = boto3.client("textract", config=BOTO_CONFIG)
    response = textract.detect_document_text(Document={"Bytes": pdf_bytes})
    lines = [block["Text"] for block in response["Blocks"] if block["BlockType"] == "LINE"]
    return "\n".join(lines)


def call_bedrock_llm(extracted_text: str, prompt_template: str) -> dict:
    """Call Bedrock Claude for structured invoice extraction."""
    bedrock = boto3.client("bedrock-runtime", config=BOTO_CONFIG)

    system_prompt = prompt_template.format(
        instructions="Extract vendor name, invoice number, date, amount, currency, and line items. Return JSON."
    )

    response = bedrock.invoke_model(
        modelId=os.environ.get("BEDROCK_MODEL_ID", "anthropic.claude-3-sonnet-20240229-v1:0"),
        contentType="application/json",
        accept="application/json",
        body=json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 1024,
            "system": system_prompt,
            "messages": [
                {"role": "user", "content": f"Extract from this invoice:\n{extracted_text}"}
            ],
        }),
    )

    import json as _json
    response_body = _json.loads(response["body"].read())
    # Claude returns JSON in content blocks
    content = response_body.get("content", [{}])
    if content and content[0].get("type") == "text":
        return _json.loads(content[0]["text"])
    return {}


def validate_extraction(data: dict) -> tuple[bool, list[str]]:
    """Validate extracted fields meet expected schema."""
    errors = []
    required = ["vendor_name", "invoice_number", "invoice_date", "amount"]
    for field in required:
        if not data.get(field):
            errors.append(f"Missing required field: {field}")
    if "amount" in data and data["amount"] <= 0:
        errors.append("Amount must be positive")
    if "invoice_date" in data and not re.match(r"\d{4}-\d{2}-\d{2}", str(data["invoice_date"])):
        errors.append(f"Invalid date format: {data['invoice_date']}")
    return len(errors) == 0, errors


def insert_to_accounting(invoice: ExtractedInvoice) -> str:
    """Insert validated invoice into accounting system (e.g., QuickBooks, Xero)."""
    # Placeholder — integrate with actual accounting API
    log.info(f"Inserting invoice {invoice.invoice_number} for {invoice.vendor_name}")
    return f"acc-{invoice.invoice_number}"


def handler(event: dict, context) -> dict:
    """Lambda entry point — triggered by S3 event or SES email rule."""
    s3_record = event["Records"][0]
    bucket = s3_record["s3"]["bucket"]["name"]
    key = s3_record["s3"]["object"]["key"]

    s3 = boto3.client("s3", config=BOTO_CONFIG)
    obj = s3.get_object(Bucket=bucket, Key=key)
    pdf_bytes = obj["Body"].read()

    extracted_text = extract_text_from_pdf(pdf_bytes)

    with open("prompts/invoice_extraction.txt") as f:
        prompt_template = f.read()

    raw_data = call_bedrock_llm(extracted_text, prompt_template)

    is_valid, errors = validate_extraction(raw_data)
    if not is_valid:
        log.error(f"Validation failed: {errors}")
        # Send to exception queue for manual review
        sqs = boto3.client("sqs", config=BOTO_CONFIG)
        sqs.send_message(
            QueueUrl=os.environ["EXCEPTION_QUEUE_URL"],
            MessageBody=json.dumps({"bucket": bucket, "key": key, "errors": errors}),
        )
        return {"statusCode": 400, "body": json.dumps({"error": "Validation failed", "details": errors})}

    invoice = ExtractedInvoice(**raw_data, raw_text=extracted_text, confidence=raw_data.get("confidence", 0.0))
    record_id = insert_to_accounting(invoice)

    log.info(f"Invoice processed: {record_id}")
    return {"statusCode": 200, "body": json.dumps({"record_id": record_id, "confidence": invoice.confidence})}


if __name__ == "__main__":
    import yaml
    with open("config.yaml") as f:
        config = yaml.safe_load(f)
    test_event = {"Records": [{"s3": {"bucket": {"name": "test-bucket"}, "object": {"key": "invoices/test.pdf"}}}]}
    print(handler(test_event, None))
