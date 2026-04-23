# tests/test_ebs_unattached.py

import os
import sys
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from checks.ebs_unattached import EBSUnattachedCheck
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


def make_mock_volume(volume_id, volume_type, size_gb, tags=None):
    return {
        "VolumeId": volume_id,
        "VolumeType": volume_type,
        "Size": size_gb,
        "Tags": tags or []
    }


def test_demo_returns_check_result():
    check = EBSUnattachedCheck()
    result = check.safe_run(demo_config("full"))
    assert isinstance(result, CheckResult)


def test_demo_check_id():
    check = EBSUnattachedCheck()
    result = check.safe_run(demo_config("full"))
    assert result.check_id == "ebs_unattached"


def test_demo_category_is_cost_savings():
    check = EBSUnattachedCheck()
    result = check.safe_run(demo_config("full"))
    assert result.category == "cost_savings"


def test_demo_full_returns_two_findings():
    check = EBSUnattachedCheck()
    result = check.safe_run(demo_config("full"))
    assert result.resource_count == 2


def test_demo_empty_returns_zero_findings():
    check = EBSUnattachedCheck()
    result = check.safe_run(demo_config("empty"))
    assert result.resource_count == 0


def test_demo_partial_returns_one_finding():
    check = EBSUnattachedCheck()
    result = check.safe_run(demo_config("partial"))
    assert result.resource_count == 1


def test_demo_savings_greater_than_zero_for_full():
    check = EBSUnattachedCheck()
    result = check.safe_run(demo_config("full"))
    assert result.estimated_monthly_savings > 0


def test_demo_findings_have_resource_ids():
    check = EBSUnattachedCheck()
    result = check.safe_run(demo_config("full"))
    for finding in result.findings:
        assert finding.resource_id != ""


def test_demo_findings_have_metadata():
    check = EBSUnattachedCheck()
    result = check.safe_run(demo_config("full"))
    for finding in result.findings:
        assert "volume_type" in finding.metadata
        assert "size_gb" in finding.metadata


def test_demo_has_notes():
    check = EBSUnattachedCheck()
    result = check.safe_run(demo_config("full"))
    assert len(result.notes) > 0


def test_demo_full_savings_calculation():
    check = EBSUnattachedCheck()
    result = check.safe_run(demo_config("full"))
    assert result.estimated_monthly_savings == 42.00


@patch("checks.ebs_unattached.boto3")
def test_demo_mode_does_not_call_boto3(mock_boto3):
    check = EBSUnattachedCheck()
    result = check.safe_run(demo_config("full"))
    assert isinstance(result, CheckResult)
    mock_boto3.Session.assert_not_called()


@patch("checks.ebs_unattached.boto3")
def test_live_returns_check_result(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_volumes.return_value = {"Volumes": []}

    check = EBSUnattachedCheck()
    result = check.safe_run(live_config())
    assert isinstance(result, CheckResult)


@patch("checks.ebs_unattached.boto3")
def test_live_no_volumes_returns_empty(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_volumes.return_value = {"Volumes": []}

    check = EBSUnattachedCheck()
    result = check.safe_run(live_config())
    assert result.resource_count == 0
    assert result.estimated_monthly_savings == 0.0


@patch("checks.ebs_unattached.boto3")
def test_live_one_volume_found(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_volumes.return_value = {
        "Volumes": [
            make_mock_volume("vol-111", "gp3", 200)
        ]
    }

    check = EBSUnattachedCheck()
    result = check.safe_run(live_config())
    assert result.resource_count == 1
    assert result.findings[0].resource_id == "vol-111"


@patch("checks.ebs_unattached.boto3")
def test_live_extracts_name_tag(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_volumes.return_value = {
        "Volumes": [
            make_mock_volume(
                "vol-222", "gp2", 50,
                tags=[{"Key": "Name", "Value": "MyDataDisk"}]
            )
        ]
    }

    check = EBSUnattachedCheck()
    result = check.safe_run(live_config())
    assert result.findings[0].resource_name == "MyDataDisk"


@patch("checks.ebs_unattached.boto3")
def test_live_unnamed_when_no_tags(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_volumes.return_value = {
        "Volumes": [
            make_mock_volume("vol-333", "gp2", 50, tags=[])
        ]
    }

    check = EBSUnattachedCheck()
    result = check.safe_run(live_config())
    assert result.findings[0].resource_name == "Unnamed"


@patch("checks.ebs_unattached.boto3")
def test_live_cost_calculated_correctly(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_volumes.return_value = {
        "Volumes": [
            make_mock_volume("vol-444", "gp3", 100)
        ]
    }

    check = EBSUnattachedCheck()
    result = check.safe_run(live_config())
    assert result.findings[0].estimated_monthly_cost == 8.00


@patch("checks.ebs_unattached.boto3")
def test_live_aws_error_handled_gracefully(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_volumes.side_effect = Exception("AWS connection refused")

    check = EBSUnattachedCheck()
    result = check.safe_run(live_config())
    assert isinstance(result, CheckResult)
    assert result.resource_count == 0
    assert len(result.notes) > 0


def test_extract_name_tag_found():
    check = EBSUnattachedCheck()
    tags = [{"Key": "Name", "Value": "MyDisk"}]
    assert check._extract_name_tag(tags) == "MyDisk"


def test_extract_name_tag_not_found():
    check = EBSUnattachedCheck()
    tags = [{"Key": "Environment", "Value": "prod"}]
    assert check._extract_name_tag(tags) == "Unnamed"


def test_extract_name_tag_empty_list():
    check = EBSUnattachedCheck()
    assert check._extract_name_tag([]) == "Unnamed"