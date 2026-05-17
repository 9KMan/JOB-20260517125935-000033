"""Tests for invoice processing pipeline."""
import pytest, json, os
from automations.invoice_processing.main import validate_extraction


def test_validate_extraction_valid():
    data = {
        "vendor_name": "Acme Corp",
        "invoice_number": "INV-001",
        "invoice_date": "2026-05-01",
        "amount": 1500.00,
        "currency": "USD",
    }
    is_valid, errors = validate_extraction(data)
    assert is_valid is True
    assert len(errors) == 0


def test_validate_extraction_missing_amount():
    data = {
        "vendor_name": "Acme Corp",
        "invoice_number": "INV-001",
        "invoice_date": "2026-05-01",
    }
    is_valid, errors = validate_extraction(data)
    assert is_valid is False
    assert any("amount" in e.lower() for e in errors)


def test_validate_extraction_negative_amount():
    data = {
        "vendor_name": "Acme Corp",
        "invoice_number": "INV-001",
        "invoice_date": "2026-05-01",
        "amount": -100.0,
    }
    is_valid, errors = validate_extraction(data)
    assert is_valid is False


def test_validate_extraction_invalid_date():
    data = {
        "vendor_name": "Acme Corp",
        "invoice_number": "INV-001",
        "invoice_date": "01/05/2026",
        "amount": 100.0,
    }
    is_valid, errors = validate_extraction(data)
    assert is_valid is False
    assert any("date format" in e for e in errors)
