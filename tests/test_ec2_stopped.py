# tests/test_ec2_stopped.py

import os
import sys
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from checks.ec2_stopped import EC2StoppedCheck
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


def make_instance(instance_id, instance_type="t3.micro", tags=None, state="stopped"):
    return {
        "InstanceId": instance_id,
        "InstanceType": instance_type,
        "State": {"Name": state},
        "Tags": tags or []
    }


def test_demo_returns_check_result():
    check = EC2StoppedCheck()
    result = check.safe_run(demo_config("full"))
    assert isinstance(result, CheckResult)


def test_demo_check_id():
    check = EC2StoppedCheck()
    result = check.safe_run(demo_config("full"))
    assert result.check_id == "ec2_stopped"


def test_demo_category_is_informational():
    check = EC2StoppedCheck()
    result = check.safe_run(demo_config("full"))
    assert result.category == "informational"


def test_demo_full_returns_two_findings():
    check = EC2StoppedCheck()
    result = check.safe_run(demo_config("full"))
    assert result.resource_count == 2


def test_demo_empty_returns_zero_findings():
    check = EC2StoppedCheck()
    result = check.safe_run(demo_config("empty"))
    assert result.resource_count == 0


def test_demo_partial_returns_one_finding():
    check = EC2StoppedCheck()
    result = check.safe_run(demo_config("partial"))
    assert result.resource_count == 1


def test_demo_savings_are_zero():
    check = EC2StoppedCheck()
    result = check.safe_run(demo_config("full"))
    assert result.estimated_monthly_savings == 0.0


def test_demo_has_notes():
    check = EC2StoppedCheck()
    result = check.safe_run(demo_config("full"))
    assert len(result.notes) > 0


@patch("checks.ec2_stopped.boto3")
def test_demo_mode_does_not_call_boto3(mock_boto3):
    check = EC2StoppedCheck()
    result = check.safe_run(demo_config("full"))
    assert isinstance(result, CheckResult)
    mock_boto3.Session.assert_not_called()


@patch("checks.ec2_stopped.boto3")
def test_live_returns_check_result(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_instances.return_value = {"Reservations": []}

    check = EC2StoppedCheck()
    result = check.safe_run(live_config())
    assert isinstance(result, CheckResult)


@patch("checks.ec2_stopped.boto3")
def test_live_no_instances_returns_empty(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_instances.return_value = {"Reservations": []}

    check = EC2StoppedCheck()
    result = check.safe_run(live_config())
    assert result.resource_count == 0
    assert result.estimated_monthly_savings == 0.0


@patch("checks.ec2_stopped.boto3")
def test_live_one_stopped_instance_found(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_instances.return_value = {
        "Reservations": [
            {"Instances": [make_instance("i-111")]}
        ]
    }

    check = EC2StoppedCheck()
    result = check.safe_run(live_config())
    assert result.resource_count == 1
    assert result.findings[0].resource_id == "i-111"


@patch("checks.ec2_stopped.boto3")
def test_live_extracts_name_tag(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_instances.return_value = {
        "Reservations": [
            {
                "Instances": [
                    make_instance("i-222", tags=[{"Key": "Name", "Value": "AppServer"}])
                ]
            }
        ]
    }

    check = EC2StoppedCheck()
    result = check.safe_run(live_config())
    assert result.findings[0].resource_name == "AppServer"


@patch("checks.ec2_stopped.boto3")
def test_live_unnamed_when_no_tags(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_instances.return_value = {
        "Reservations": [
            {"Instances": [make_instance("i-333", tags=[])]}
        ]
    }

    check = EC2StoppedCheck()
    result = check.safe_run(live_config())
    assert result.findings[0].resource_name == "Unnamed"


@patch("checks.ec2_stopped.boto3")
def test_live_running_instances_excluded_by_filter(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_instances.return_value = {"Reservations": []}

    check = EC2StoppedCheck()
    result = check.safe_run(live_config())
    assert result.resource_count == 0


@patch("checks.ec2_stopped.boto3")
def test_live_metadata_contains_instance_type_and_state(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_instances.return_value = {
        "Reservations": [
            {"Instances": [make_instance("i-444", instance_type="t3.large", state="stopped")]}
        ]
    }

    check = EC2StoppedCheck()
    result = check.safe_run(live_config())
    assert result.findings[0].metadata["instance_type"] == "t3.large"
    assert result.findings[0].metadata["state"] == "stopped"


@patch("checks.ec2_stopped.boto3")
def test_live_aws_error_handled_gracefully(mock_boto3):
    mock_ec2 = MagicMock()
    mock_boto3.Session.return_value.client.return_value = mock_ec2
    mock_ec2.describe_instances.side_effect = Exception("AWS connection refused")

    check = EC2StoppedCheck()
    result = check.safe_run(live_config())
    assert isinstance(result, CheckResult)
    assert result.resource_count == 0
    assert len(result.notes) > 0


def test_extract_name_tag_found():
    check = EC2StoppedCheck()
    tags = [{"Key": "Name", "Value": "AppServer"}]
    assert check._extract_name_tag(tags) == "AppServer"


def test_extract_name_tag_not_found():
    check = EC2StoppedCheck()
    tags = [{"Key": "Environment", "Value": "prod"}]
    assert check._extract_name_tag(tags) == "Unnamed"


def test_extract_name_tag_empty_list():
    check = EC2StoppedCheck()
    assert check._extract_name_tag([]) == "Unnamed"