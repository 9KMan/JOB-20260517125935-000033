"""Tests for anomaly detection."""
import pytest, numpy as np
from automations.anomaly_detection.main import compute_z_score, detect_anomaly_zscore


def test_z_score_normal():
    z = compute_z_score(value=100.0, mean=100.0, std=10.0)
    assert abs(z) < 0.01


def test_z_score_high():
    z = compute_z_score(value=130.0, mean=100.0, std=10.0)
    assert abs(z - 3.0) < 0.01


def test_z_score_low():
    z = compute_z_score(value=70.0, mean=100.0, std=10.0)
    assert abs(z + 3.0) < 0.01


def test_z_score_zero_std():
    z = compute_z_score(value=100.0, mean=100.0, std=0.0)
    assert z == 0.0


def test_anomaly_detected():
    assert detect_anomaly_zscore(amount=150.0, mean=100.0, std=10.0, threshold=3.0) is True


def test_anomaly_not_detected():
    assert detect_anomaly_zscore(amount=105.0, mean=100.0, std=10.0, threshold=3.0) is False


def test_anomaly_threshold_edge():
    assert detect_anomaly_zscore(amount=130.0, mean=100.0, std=10.0, threshold=3.0) is True
    assert detect_anomaly_zscore(amount=129.9, mean=100.0, std=10.0, threshold=3.0) is False
