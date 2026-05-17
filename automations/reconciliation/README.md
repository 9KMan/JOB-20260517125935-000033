# Reconciliation Automation

EventBridge-triggered daily reconciliation between Plaid bank transactions and internal accounting records.

## Trigger
- EventBridge rule: `0 8 * * ?` (daily 8 AM UTC)

## Setup
```bash
pip install -r requirements.txt
cp config.yaml config.yaml.local  # fill in your values
```

## Run locally
```bash
python main.py
```

## AWS Resources Created
- Lambda function (`reconciliation-automation`)
- EventBridge rule
- IAM role (read Plaid, read internal S3 bucket, send SES)
