# tests/test_eip_unused.py

import os
import sys
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from checks.eip_unused import EIPUnusedCheck
from models import AppConfig, AWSConfig, CheckResult, ReportConfig


def demo_config(dataset="full") -> AppConfig:
    config = AppConfig(
        demo_mode=True,
        business_name="Test Co",
        cloud_provider="aws",
        aws=AWSConfig(
            access_key_id="",
            secret_access_key="",
            region="us-east-1"
        ),
        report=ReportConfig(
            format="html",
            output_folder="reports"
        ),
        checks={}
    )
    setattr(config, "demo_dataset", dataset)
    return config


def live_config() -> AppConfig:
    return AppConfig(
        demo_mode=False,
        business_name="Test Co",
        cloud_provider="aws",
        aws=AWSConfig(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            region="us-east-1"
        ),
        report=ReportConfig(
            format="html",
            output_folder="reports"
        ),
        checks={}
    )


def make_mock_address(allocation_id, public_ip, tags=None, associated=False):
    item = {
        "AllocationId": allocation_id,
        "PublicIp": public_ip,
        "Tags": tags or []
    }
    if associated:
        item["AssociationId"] = "eipassoc-123"
    return item


def test_demo_returns_check_result():
    check = EIPUnusedCheck()
    result = check.safe_run(demo_config("full"))
    assert isinstance(result, CheckResult)


def test_demo_check_id():
    check = EIPUnusedCheck()
    result = check.safe_run(demo_config("full"))
    assert result.check_id == "eip_unused"


def test_demo_category_is_cost_savings():
    check = EIPUnusedCheck()
    result = check.safe_run(demo_config("full"))
    assert result.category == "cost_savings"


def test_demo_full_returns_two_findings():
    check = EIPUnusedCheck()
    result = check.safe_run(demo_config("full"))
    assert result.resource_count == 2


def test_demo_empty_returns_zero_findings():
    check = EIPUnusedCheck()
    result = check.safe_run(demo_config("empty"))
    assert result.resource_count == 0


def test_demo_partial_returns_zero_findings():
    check = EIPUnusedCheck()
    result = check.safe_run(demo_config("partial"))
    assert result.resource_count == 0


def test_demo_total_savings_matches_expected():
    check = EIPUnusedCheck()
    result = check.safe_run(demo_config("full"))
    assert result.estimated_monthly_savings == 7.30


def test_demo_findings_have_public_ip_metadata():
    check = EIPUnusedCheck()
    result = check.safe_run(demo_config("full"))
    for finding in result.findings:
        assert "public_ip" in finding.metadata


def test_demo_has_notes():
    check = EIPUnusedCheck()
    result = check.safe_run(demo_config("full"))
    assert len(result.notes) > 0


@patch("checks.eip_unused.boto3")
def test_demo_mode_does_not_call_boto3(mock_boto3):
    check = EIPUnusedCheck()
    result = check.safe_run(demo_config("full"))
    assert isinstance(result, CheckResult)
    mock_boto3.Session.assert_not_called()


@patch("checks.eip_unused.boto3")
def test_live_returns_check_result(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_addresses.return_value = {"Addresses": []}

    check = EIPUnusedCheck()
    result = check.safe_run(live_config())
    assert isinstance(result, CheckResult)


@patch("checks.eip_unused.boto3")
def test_live_no_addresses_returns_empty(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_addresses.return_value = {"Addresses": []}

    check = EIPUnusedCheck()
    result = check.safe_run(live_config())
    assert result.resource_count == 0
    assert result.estimated_monthly_savings == 0.0


@patch("checks.eip_unused.boto3")
def test_live_unused_eip_found(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_addresses.return_value = {
        "Addresses": [
            make_mock_address("eipalloc-111", "3.90.1.10")
        ]
    }

    check = EIPUnusedCheck()
    result = check.safe_run(live_config())
    assert result.resource_count == 1
    assert result.findings[0].resource_id == "eipalloc-111"


@patch("checks.eip_unused.boto3")
def test_live_associated_eip_ignored(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_addresses.return_value = {
        "Addresses": [
            make_mock_address("eipalloc-222", "3.90.1.11", associated=True)
        ]
    }

    check = EIPUnusedCheck()
    result = check.safe_run(live_config())
    assert result.resource_count == 0


@patch("checks.eip_unused.boto3")
def test_live_extracts_name_tag(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_addresses.return_value = {
        "Addresses": [
            make_mock_address(
                "eipalloc-333",
                "3.90.1.12",
                tags=[{"Key": "Name", "Value": "StaticIP"}]
            )
        ]
    }

    check = EIPUnusedCheck()
    result = check.safe_run(live_config())
    assert result.findings[0].resource_name == "StaticIP"


@patch("checks.eip_unused.boto3")
def test_live_unnamed_when_no_tags(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_addresses.return_value = {
        "Addresses": [
            make_mock_address("eipalloc-444", "3.90.1.13", tags=[])
        ]
    }

    check = EIPUnusedCheck()
    result = check.safe_run(live_config())
    assert result.findings[0].resource_name == "Unnamed"


@patch("checks.eip_unused.boto3")
def test_live_cost_is_flat_rate(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_addresses.return_value = {
        "Addresses": [
            make_mock_address("eipalloc-555", "3.90.1.14")
        ]
    }

    check = EIPUnusedCheck()
    result = check.safe_run(live_config())
    assert result.findings[0].estimated_monthly_cost == 3.65


@patch("checks.eip_unused.boto3")
def test_live_aws_error_handled_gracefully(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_addresses.side_effect = Exception("AWS connection refused")

    check = EIPUnusedCheck()
    result = check.safe_run(live_config())
    assert isinstance(result, CheckResult)
    assert result.resource_count == 0
    assert len(result.notes) > 0


def test_extract_name_tag_found():
    check = EIPUnusedCheck()
    tags = [{"Key": "Name", "Value": "StaticIP"}]
    assert check._extract_name_tag(tags) == "StaticIP"


def test_extract_name_tag_not_found():
    check = EIPUnusedCheck()
    tags = [{"Key": "Environment", "Value": "prod"}]
    assert check._extract_name_tag(tags) == "Unnamed"


def test_extract_name_tag_empty_list():
    check = EIPUnusedCheck()
    assert check._extract_name_tag([]) == "Unnamed"