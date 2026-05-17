"""Reconciliation Automation Pattern.
Triggered daily via EventBridge → Lambda → Plaid API → discrepancy report.
"""
from __future__ import annotations
import os, json, logging, math
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Optional

import boto3
from botocore.config import Config as BotoConfig

log = logging.getLogger(__name__)
log.setLevel(logging.INFO)

BOTO_CONFIG = BotoConfig(retries={"max_attempts": 3, "mode": "standard"})


@dataclass
class Transaction:
    id: str
    amount: float
    date: str
    category: str
    account_id: str
    pending: bool = False


@dataclass
class ReconciliationResult:
    matched: int
    discrepancies: list[dict]
    unreconciled: list[dict]
    summary_ts: str


def fetch_plaid_transactions(access_token: str, start_date: str, end_date: str) -> list[Transaction]:
    """Fetch transactions from Plaid API."""
    client = boto3.client("plaid", config=BOTO_CONFIG)
    response = client.transactions_get(
        access_token=access_token,
        start_date=start_date,
        end_date=end_date,
    )
    transactions = []
    for t in response["transactions"]:
        transactions.append(Transaction(
            id=t["transaction_id"],
            amount=float(t["amount"]),
            date=t["date"],
            category=t.get("category", ["Unknown"])[0],
            account_id=t["account_id"],
            pending=t.get("pending", False),
        ))
    return transactions


def fetch_internal_records(bucket: str, key: str) -> list[dict]:
    """Fetch internal accounting records from S3."""
    s3 = boto3.client("s3", config=BOTO_CONFIG)
    obj = s3.get_object(Bucket=bucket, Key=key)
    return json.loads(obj["Body"].read()])


def reconcile(transactions: list[Transaction], internal_records: list[dict]) -> ReconciliationResult:
    """Compare Plaid transactions against internal records."""
    internal_map = {str(r["id"]): r for r in internal_records}
    discrepancies = []
    unreconciled = []

    for txn in transactions:
        key = str(txn.id)
        if key not in internal_map:
            unreconciled.append(asdict(txn))
        else:
            rec = internal_map[key]
            if abs(txn.amount - float(rec.get("amount", 0))) > 0.01:
                discrepancies.append({
                    "transaction_id": txn.id,
                    "plaid_amount": txn.amount,
                    "internal_amount": rec.get("amount"),
                    "date": txn.date,
                })
            del internal_map[key]

    # Leftover internal records not in Plaid
    for remaining in internal_map.values():
        discrepancies.append({
            "transaction_id": remaining.get("id"),
            "plaid_amount": 0,
            "internal_amount": remaining.get("amount"),
            "missing_from_plaid": True,
        })

    return ReconciliationResult(
        matched=len(transactions) - len(discrepancies) - len(unreconciled),
        discrepancies=discrepancies,
        unreconciled=unreconciled,
        summary_ts=datetime.now(timezone.utc).isoformat(),
    )


def send_alert(result: ReconciliationResult, channel: str = "email"):
    """Send discrepancy alert via SES or Slack."""
    if not result.discrepancies and not result.unreconciled:
        log.info("Reconciliation clean — no alerts sent")
        return

    subject = f"Reconciliation Alert: {len(result.discrepancies)} discrepancies"
    body = json.dumps(result.discrepancies, indent=2)

    if channel == "email":
        ses = boto3.client("ses", config=BOTO_CONFIG)
        ses.send_email(
            Source=os.environ["ALERT_FROM_EMAIL"],
            Destination={"ToAddresses": [os.environ["ALERT_TO_EMAIL"]]},
            Message={
                "Subject": {"Data": subject},
                "Body": {"Text": {"Data": body}},
            },
        )
    log.warning(f"Alert sent: {subject}")


def handler(event: dict, context) -> dict:
    """Lambda entry point — triggered by EventBridge (daily)."""
    log.info(f"Reconciliation run started: {event}")

    access_token = os.environ["PLAID_ACCESS_TOKEN"]
    start_date = event.get("start_date", os.environ.get("DEFAULT_START_DATE", "2026-01-01"))
    end_date = event.get("end_date", os.environ.get("DEFAULT_END_DATE", "2026-12-31"))
    internal_bucket = os.environ["INTERNAL_RECORDS_BUCKET"]
    internal_key = os.environ["INTERNAL_RECORDS_KEY"]

    transactions = fetch_plaid_transactions(access_token, start_date, end_date)
    internal_records = fetch_internal_records(internal_bucket, internal_key)

    result = reconcile(transactions, internal_records)
    log.info(f"Reconciliation result: matched={result.matched}, discrepancies={len(result.discrepancies)}")

    send_alert(result, channel=os.environ.get("ALERT_CHANNEL", "email"))

    return {"statusCode": 200, "body": json.dumps(asdict(result))}


if __name__ == "__main__":
    # Local test
    import yaml
    with open("config.yaml") as f:
        config = yaml.safe_load(f)
    test_event = {"start_date": "2026-01-01", "end_date": "2026-05-17"}
    print(handler(test_event, None))
