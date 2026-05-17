"""Tests for AI feature modules."""
import pytest, json
from ai_features.reconciliation_ai.app import ReconciliationInsight
from ai_features.invoice_parser.app import ParsedInvoice, validate_fields
from ai_features.anomaly_detector.app import AnomalyExplanation


def test_validate_fields_valid():
    data = {"vendor_name": "Acme", "invoice_number": "123", "invoice_date": "2026-05-01", "amount": 100.0}
    is_valid, errors = validate_fields(data)
    assert is_valid is True
    assert len(errors) == 0


def test_validate_fields_missing_vendor():
    data = {"invoice_number": "123", "invoice_date": "2026-05-01", "amount": 100.0}
    is_valid, errors = validate_fields(data)
    assert is_valid is False
    assert "vendor_name missing" in errors


def test_validate_fields_negative_amount():
    data = {"vendor_name": "Acme", "invoice_number": "123", "invoice_date": "2026-05-01", "amount": -50.0}
    is_valid, errors = validate_fields(data)
    assert is_valid is False
    assert "amount negative" in errors


def test_validate_fields_bad_date_format():
    data = {"vendor_name": "Acme", "invoice_number": "123", "invoice_date": "May 1, 2026", "amount": 100.0}
    is_valid, errors = validate_fields(data)
    assert is_valid is False
    assert any("date format" in e for e in errors)


def test_parsed_invoice_defaults():
    inv = ParsedInvoice(vendor_name="Acme", invoice_number="123", invoice_date="2026-05-01", amount=100.0, currency="USD")
    assert inv.confidence == 0.0
    assert inv.warnings == []
    assert inv.hallucination_risk == "low"


def test_reconciliation_insight_dataclass():
    insight = ReconciliationInsight(
        explanation="Small rounding difference",
        confidence=0.85,
        source_facts=["plaid_amount=100.00", "internal_amount=99.99"],
        recommendation="Accept and log",
        hallucination_risk="low",
    )
    assert insight.confidence == 0.85
    assert insight.hallucination_risk == "low"


def test_anomaly_explanation_dataclass():
    exp = AnomalyExplanation(
        cause_hypothesis="Duplicate charge",
        severity="high",
        recommended_action="Flag for review",
        confidence=0.72,
        supporting_evidence=["txn_id appears twice in feed"],
        hallucination_risk="low",
    )
    assert exp.severity == "high"
    assert exp.confidence == 0.72
