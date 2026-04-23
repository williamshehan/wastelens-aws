import pytest

from aws_session import (
    validate_aws_config,
    create_aws_session,
    create_aws_client,
    validate_aws_session,
)
from models import AppConfig, AWSConfig, ReportConfig


def make_config(demo_mode=True, region="us-east-1", access_key_id="", secret_access_key=""):
    return AppConfig(
        demo_mode=demo_mode,
        business_name="Demo Company",
        cloud_provider="aws",
        aws=AWSConfig(
            access_key_id=access_key_id,
            secret_access_key=secret_access_key,
            region=region,
        ),
        report=ReportConfig(
            format="html",
            output_folder="reports",
        ),
        checks={},
    )


def test_validate_aws_config_demo_mode_allows_missing_values():
    config = make_config(demo_mode=True)
    validate_aws_config(config)


def test_validate_aws_config_live_mode_requires_region():
    config = make_config(
        demo_mode=False,
        region="",
        access_key_id="test-key",
        secret_access_key="test-secret",
    )

    with pytest.raises(ValueError, match="AWS region is required in live mode."):
        validate_aws_config(config)


def test_validate_aws_config_live_mode_requires_access_key():
    config = make_config(
        demo_mode=False,
        region="us-east-1",
        access_key_id="",
        secret_access_key="test-secret",
    )

    with pytest.raises(ValueError, match="AWS access key ID is required in live mode."):
        validate_aws_config(config)


def test_validate_aws_config_live_mode_requires_secret_key():
    config = make_config(
        demo_mode=False,
        region="us-east-1",
        access_key_id="test-key",
        secret_access_key="",
    )

    with pytest.raises(ValueError, match="AWS secret access key is required in live mode."):
        validate_aws_config(config)


def test_create_aws_session_returns_none_in_demo_mode():
    config = make_config(demo_mode=True)

    session = create_aws_session(config)

    assert session is None


def test_create_aws_session_builds_boto3_session(monkeypatch):
    config = make_config(
        demo_mode=False,
        region="us-east-1",
        access_key_id="test-key",
        secret_access_key="test-secret",
    )

    captured = {}

    class FakeSession:
        def __init__(self, aws_access_key_id, aws_secret_access_key, region_name):
            captured["aws_access_key_id"] = aws_access_key_id
            captured["aws_secret_access_key"] = aws_secret_access_key
            captured["region_name"] = region_name

    monkeypatch.setattr("aws_session.boto3.Session", FakeSession)

    session = create_aws_session(config)

    assert isinstance(session, FakeSession)
    assert captured["aws_access_key_id"] == "test-key"
    assert captured["aws_secret_access_key"] == "test-secret"
    assert captured["region_name"] == "us-east-1"


def test_create_aws_client_returns_none_in_demo_mode():
    config = make_config(demo_mode=True)

    client = create_aws_client(config, "ec2")

    assert client is None


def test_create_aws_client_returns_service_client(monkeypatch):
    config = make_config(
        demo_mode=False,
        region="us-east-1",
        access_key_id="test-key",
        secret_access_key="test-secret",
    )

    class FakeSession:
        def client(self, service_name):
            return {"service_name": service_name}

    monkeypatch.setattr("aws_session.create_aws_session", lambda passed_config: FakeSession())

    client = create_aws_client(config, "ec2")

    assert client == {"service_name": "ec2"}


def test_validate_aws_session_demo_mode_does_nothing():
    config = make_config(demo_mode=True)
    validate_aws_session(config)


def test_validate_aws_session_calls_sts(monkeypatch):
    config = make_config(
        demo_mode=False,
        region="us-east-1",
        access_key_id="test-key",
        secret_access_key="test-secret",
    )

    calls = {"called": False}

    class FakeSTSClient:
        def get_caller_identity(self):
            calls["called"] = True
            return {"Account": "123456789012"}

    class FakeSession:
        def client(self, service_name):
            assert service_name == "sts"
            return FakeSTSClient()

    monkeypatch.setattr("aws_session.create_aws_session", lambda passed_config: FakeSession())

    validate_aws_session(config)

    assert calls["called"] is True