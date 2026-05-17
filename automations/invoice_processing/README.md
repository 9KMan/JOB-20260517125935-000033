# Invoice Processing Pipeline

S3-triggered Lambda pipeline: PDF invoice → Textract → Bedrock LLM → validation → accounting system.

## Trigger
S3 PUT event on `invoices/` prefix → Lambda

## Setup
```bash
pip install -r requirements.txt
cp config.yaml config.yaml.local
```

## Run locally
```bash
python main.py
```
