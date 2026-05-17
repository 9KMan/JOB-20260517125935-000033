"""Tests for reconciliation automation."""
import pytest, json, os
from automations.reconciliation.main import reconcile, Transaction, ReconciliationResult


def test_reconcile_matches_clean():
    transactions = [
        Transaction(id="t1", amount=100.0, date="2026-05-01", category="groceries", account_id="acc_1"),
        Transaction(id="t2", amount=200.0, date="2026-05-02", category="utilities", account_id="acc_1"),
    ]
    internal = [
        {"id": "t1", "amount": 100.0},
        {"id": "t2", "amount": 200.0},
    ]
    result = reconcile(transactions, internal)
    assert result.matched == 2
    assert len(result.discrepancies) == 0


def test_reconcile_detects_amount_mismatch():
    transactions = [
        Transaction(id="t1", amount=100.0, date="2026-05-01", category="groceries", account_id="acc_1"),
    ]
    internal = [{"id": "t1", "amount": 150.0}]  # different amount
    result = reconcile(transactions, internal)
    assert result.matched == 0
    assert len(result.discrepancies) == 1
    assert result.discrepancies[0]["plaid_amount"] == 100.0
    assert result.discrepancies[0]["internal_amount"] == 150.0


def test_reconcile_unmatched_transaction():
    transactions = [
        Transaction(id="t1", amount=100.0, date="2026-05-01", category="groceries", account_id="acc_1"),
    ]
    internal = []  # no internal records
    result = reconcile(transactions, internal)
    assert result.matched == 0
    assert len(result.unreconciled) == 1


def test_reconcile_missing_from_plaid():
    transactions = []  # no transactions from Plaid
    internal = [{"id": "t1", "amount": 100.0}]
    result = reconcile(transactions, internal)
    assert result.matched == 0
    assert len(result.discrepancies) == 1
    assert result.discrepancies[0].get("missing_from_plaid") is True
