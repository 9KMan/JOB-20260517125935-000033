"""Cash Flow Forecasting.
Daily trigger → Plaid/Stripe balances → LLM analysis → forecast report → S3/SES/Slack.
"""
from __future__ import annotations
import os, json, logging, math
from dataclasses import dataclass, asdict
from datetime import datetime, timezone, timedelta
from typing import Optional

import boto3
from botocore.config import Config as BotoConfig

log = logging.getLogger(__name__)
log.setLevel(logging.INFO)

BOTO_CONFIG = BotoConfig(retries={"max_attempts": 3, "mode": "standard"})


@dataclass
class CashPosition:
    account_id: str
    balance: float
    account_type: str
    currency: str
    as_of: str


@dataclass
class ForecastReport:
    current_balance: float
    projected_balance_30d: float
    projected_balance_90d: float
    inflows_30d: float
    outflows_30d: float
    anomalies: list[str]
    recommendations: list[str]
    confidence: float
    generated_at: str


def fetch_balances(access_token: str) -> list[CashPosition]:
    """Fetch current balances from Plaid."""
    client = boto3.client("plaid", config=BOTO_CONFIG)
    response = client.accounts_balance_get(access_token=access_token)
    positions = []
    for acct in response["accounts"]:
        positions.append(CashPosition(
            account_id=acct["account_id"],
            balance=float(acct["balances"]["current"] or 0),
            account_type=acct["type"],
            currency=acct["balances"].get("iso_currency_code", "USD"),
            as_of=acct["balances"].get("last_updated_date", ""),
        ))
    return positions


def fetch_outstanding_invoices(quickbooks_realm_id: str) -> list[dict]:
    """Fetch outstanding invoices from accounting system."""
    # Placeholder — integrate with QuickBooks/Xero API
    return []


def analyze_with_bedrock(positions: list[CashPosition], invoices: list[dict], days: int = 30) -> dict:
    """Use Bedrock to generate cash flow analysis and forecast."""
    bedrock = boto3.client("bedrock-runtime", config=BOTO_CONFIG)

    total_balance = sum(p.balance for p in positions)
    accounts_data = json.dumps([asdict(p) for p in positions], indent=2)

    prompt = f"""Analyze the following cash positions and outstanding invoices. Generate a {days}-day cash flow forecast.

Current positions (total {total_balance}):
{accounts_data}

Outstanding invoices:
{json.dumps(invoices, indent=2)}

Return JSON with:
- projected_balance_30d
- projected_balance_90d
- inflows_30d (expected payments received)
- outflows_30d (expected payments made)
- anomalies (any concerning patterns)
- recommendations (actions to improve cash position)
- confidence (0.0-1.0)"""

    response = bedrock.invoke_model(
        modelId=os.environ.get("BEDROCK_MODEL_ID", "anthropic.claude-3-sonnet-20240229-v1:0"),
        contentType="application/json",
        accept="application/json",
        body=json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 1536,
            "messages": [{"role": "user", "content": prompt}],
        }),
    )
    response_body = json.loads(response["body"].read())
    content = response_body.get("content", [{}])
    if content and content[0].get("type") == "text":
        return json.loads(content[0]["text"])
    return {}


def store_report(report: ForecastReport, bucket: str):
    """Store forecast report as JSON in S3."""
    s3 = boto3.client("s3", config=BOTO_CONFIG)
    key = f"cashflow-forecasts/{datetime.now(timezone.utc).strftime('%Y/%m/%d')}/forecast.json"
    s3.put_object(Bucket=bucket, Key=key, Body=json.dumps(asdict(report), indent=2))
    log.info(f"Report stored: s3://{bucket}/{key}")


def handler(event: dict, context) -> dict:
    """Lambda entry point — EventBridge daily trigger."""
    log.info(f"Cash flow forecast started: {event}")

    access_token = os.environ["PLAID_ACCESS_TOKEN"]
    report_bucket = os.environ["REPORT_BUCKET"]

    positions = fetch_balances(access_token)
    invoices = fetch_outstanding_invoices(os.environ.get("QB_REALM_ID", ""))

    analysis = analyze_with_bedrock(positions, invoices)

    current = sum(p.balance for p in positions)
    report = ForecastReport(
        current_balance=current,
        projected_balance_30d=analysis.get("projected_balance_30d", current),
        projected_balance_90d=analysis.get("projected_balance_90d", current),
        inflows_30d=analysis.get("inflows_30d", 0),
        outflows_30d=analysis.get("outflows_30d", 0),
        anomalies=analysis.get("anomalies", []),
        recommendations=analysis.get("recommendations", []),
        confidence=analysis.get("confidence", 0.0),
        generated_at=datetime.now(timezone.utc).isoformat(),
    )

    store_report(report, report_bucket)

    return {"statusCode": 200, "body": json.dumps(asdict(report))}


if __name__ == "__main__":
    with open("config.yaml") as f:
        import yaml
        config = yaml.safe_load(f)
    print(handler({}, None))
