# Anomaly Detection

EventBridge-triggered Lambda: statistical anomaly detection on transaction stream using z-score + Isolation Forest.

## Trigger
EventBridge rule on `aws.plaid.transactions` or SNS topic with new transactions

## Setup
```bash
pip install -r requirements.txt
cp config.yaml config.yaml.local
```

## Run locally
```bash
python main.py
```

## Detection Methods
1. **Z-score**: flag if |z| > threshold (default 3.0)
2. **Isolation Forest**: sklearn model trained on 30-day baseline
