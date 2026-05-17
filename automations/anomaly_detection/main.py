"""Anomaly Detection for Financial Transactions.
EventBridge rule on transaction stream → Lambda → statistical anomaly detection → alert.
Uses z-score and Isolation Forest from scikit-learn.
"""
from __future__ import annotations
import os, json, logging, math
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Optional

import boto3
from botocore.config import Config as BotoConfig
import numpy as np

log = logging.getLogger(__name__)
log.setLevel(logging.INFO)

BOTO_CONFIG = BotoConfig(retries={"max_attempts": 3, "mode": "standard"})


@dataclass
class AnomalyResult:
    transaction_id: str
    amount: float
    z_score: float
    anomaly_score: float
    is_anomaly: bool
    threshold: float
    detected_at: str


def get_recent_transactions(access_token: str, days: int = 30) -> list[float]:
    """Fetch last N days of transaction amounts for baseline."""
    client = boto3.client("plaid", config=BOTO_CONFIG)
    from datetime import timedelta
    end = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    start = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")

    response = client.transactions_get(
        access_token=access_token,
        start_date=start,
        end_date=end,
    )
    return [abs(float(t["amount"])) for t in response["transactions"]]


def compute_z_score(value: float, mean: float, std: float) -> float:
    if std == 0:
        return 0.0
    return (value - mean) / std


def detect_anomaly_zscore(amount: float, mean: float, std: float, threshold: float = 3.0) -> bool:
    z = compute_z_score(amount, mean, std)
    return abs(z) > threshold


def detect_anomaly_isolation_forest(scores: np.ndarray, new_score: float, contamination: float = 0.01) -> bool:
    from sklearn.ensemble import IsolationForest
    if len(scores) < 10:
        return abs(new_score - np.mean(scores)) > 3 * np.std(scores)
    clf = IsolationForest(contamination=contamination, random_state=42)
    clf.fit(scores.reshape(-1, 1))
    return clf.predict([[new_score]])[0] == -1


def handler(event: dict, context) -> dict:
    """Lambda entry point — EventBridge on transaction stream.

    Event shape: {"transaction_id": "...", "amount": 123.45, "account_id": "..."}
    """
    log.info(f"Anomaly detection event: {event}")

    txn_id = event.get("transaction_id")
    amount = abs(float(event.get("amount", 0)))

    access_token = os.environ["PLAID_ACCESS_TOKEN"]
    threshold = float(os.environ.get("ZSCORE_THRESHOLD", "3.0"))

    baseline_amounts = get_recent_transactions(access_token, days=30)
    if not baseline_amounts:
        return {"statusCode": 200, "body": json.dumps({"skipped": "no baseline data"})}

    baseline = np.array(baseline_amounts)
    mean = float(np.mean(baseline))
    std = float(np.std(baseline))

    z_score = compute_z_score(amount, mean, std)
    is_anomaly = detect_anomaly_zscore(amount, mean, std, threshold)

    result = AnomalyResult(
        transaction_id=txn_id,
        amount=amount,
        z_score=z_score,
        anomaly_score=abs(z_score),
        is_anomaly=is_anomaly,
        threshold=threshold,
        detected_at=datetime.now(timezone.utc).isoformat(),
    )

    log.info(f"Anomaly result: txn={txn_id}, z={z_score:.2f}, anomaly={is_anomaly}")

    if is_anomaly:
        sqs = boto3.client("sqs", config=BOTO_CONFIG)
        sqs.send_message(
            QueueUrl=os.environ["ALERT_QUEUE_URL"],
            MessageBody=json.dumps(asdict(result)),
        )
        log.warning(f"Anomaly detected: {txn_id} amount={amount} z={z_score:.2f}")

    return {"statusCode": 200, "body": json.dumps(asdict(result))}


if __name__ == "__main__":
    import yaml
    with open("config.yaml") as f:
        config = yaml.safe_load(f)
    test_event = {"transaction_id": "txn_test_001", "amount": 5000.00, "account_id": "acc_001"}
    print(handler(test_event, None))
