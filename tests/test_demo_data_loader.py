# tests/test_demo_data_loader.py

import os
import sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from demo_data_loader import load_demo_check_data


def test_full_dataset_ebs_has_two_findings():
    data = load_demo_check_data("ebs_unattached", "full")
    assert "findings" in data
    assert len(data["findings"]) == 2


def test_empty_dataset_ebs_has_zero_findings():
    data = load_demo_check_data("ebs_unattached", "empty")
    assert "findings" in data
    assert len(data["findings"]) == 0


def test_partial_dataset_eip_has_zero_findings():
    data = load_demo_check_data("eip_unused", "partial")
    assert "findings" in data
    assert len(data["findings"]) == 0


def test_partial_dataset_ec2_has_one_finding():
    data = load_demo_check_data("ec2_stopped", "partial")
    assert "findings" in data
    assert len(data["findings"]) == 1


def test_unknown_check_returns_empty_defaults():
    data = load_demo_check_data("does_not_exist", "full")
    assert data == {"findings": [], "notes": []}


def test_invalid_dataset_raises_value_error():
    with pytest.raises(ValueError):
        load_demo_check_data("ebs_unattached", "bogus")