# tests/test_config_loader.py

import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from config_loader import get_check_setting, is_check_enabled, load_config


def write_json(tmp_path, payload):
    config_file = tmp_path / "config.json"
    config_file.write_text(json.dumps(payload), encoding="utf-8")
    return str(config_file)


def test_load_valid_demo_config(tmp_path):
    config_path = write_json(tmp_path, {
        "demo_mode": True,
        "business_name": "Demo Company",
        "cloud_provider": "aws",
        "aws": {
            "access_key_id": "",
            "secret_access_key": "",
            "region": "us-east-1"
        },
        "checks": {
            "ebs_unattached": {"enabled": True}
        },
        "report": {
            "format": "html",
            "output_folder": "reports"
        }
    })

    config = load_config(config_path)
    assert config.demo_mode is True
    assert config.business_name == "Demo Company"
    assert config.aws.region == "us-east-1"
    assert config.report.format == "html"
    assert getattr(config, "demo_dataset") == "full"


def test_demo_mode_allows_blank_credentials(tmp_path):
    config_path = write_json(tmp_path, {
        "demo_mode": True,
        "demo_dataset": "partial",
        "business_name": "Demo Company",
        "cloud_provider": "aws",
        "aws": {
            "access_key_id": "",
            "secret_access_key": "",
            "region": "us-east-1"
        },
        "checks": {},
        "report": {
            "format": "html",
            "output_folder": "reports"
        }
    })

    config = load_config(config_path)
    assert config.demo_mode is True
    assert config.aws.access_key_id == ""
    assert config.aws.secret_access_key == ""
    assert getattr(config, "demo_dataset") == "partial"


def test_live_mode_requires_access_key(tmp_path):
    config_path = write_json(tmp_path, {
        "demo_mode": False,
        "business_name": "Live Company",
        "cloud_provider": "aws",
        "aws": {
            "access_key_id": "",
            "secret_access_key": "secret",
            "region": "us-east-1"
        },
        "checks": {},
        "report": {
            "format": "html",
            "output_folder": "reports"
        }
    })

    with pytest.raises(SystemExit) as exc:
        load_config(config_path)
    assert "access_key_id" in str(exc.value)


def test_live_mode_requires_secret_key(tmp_path):
    config_path = write_json(tmp_path, {
        "demo_mode": False,
        "business_name": "Live Company",
        "cloud_provider": "aws",
        "aws": {
            "access_key_id": "key",
            "secret_access_key": "",
            "region": "us-east-1"
        },
        "checks": {},
        "report": {
            "format": "html",
            "output_folder": "reports"
        }
    })

    with pytest.raises(SystemExit) as exc:
        load_config(config_path)
    assert "secret_access_key" in str(exc.value)


def test_missing_config_file_raises_system_exit(tmp_path):
    missing_path = tmp_path / "does_not_exist.json"

    with pytest.raises(SystemExit) as exc:
        load_config(str(missing_path))
    assert "Configuration file not found" in str(exc.value)


def test_invalid_json_raises_system_exit(tmp_path):
    config_file = tmp_path / "config.json"
    config_file.write_text("{ invalid json", encoding="utf-8")

    with pytest.raises(SystemExit) as exc:
        load_config(str(config_file))
    assert "Invalid JSON" in str(exc.value)


def test_invalid_cloud_provider_raises_system_exit(tmp_path):
    config_path = write_json(tmp_path, {
        "demo_mode": True,
        "business_name": "Demo Company",
        "cloud_provider": "azure",
        "aws": {
            "access_key_id": "",
            "secret_access_key": "",
            "region": "us-east-1"
        },
        "checks": {},
        "report": {
            "format": "html",
            "output_folder": "reports"
        }
    })

    with pytest.raises(SystemExit) as exc:
        load_config(config_path)
    assert "Unsupported cloud_provider" in str(exc.value)


def test_invalid_report_format_raises_system_exit(tmp_path):
    config_path = write_json(tmp_path, {
        "demo_mode": True,
        "business_name": "Demo Company",
        "cloud_provider": "aws",
        "aws": {
            "access_key_id": "",
            "secret_access_key": "",
            "region": "us-east-1"
        },
        "checks": {},
        "report": {
            "format": "pdf",
            "output_folder": "reports"
        }
    })

    with pytest.raises(SystemExit) as exc:
        load_config(config_path)
    assert "Unsupported report format" in str(exc.value)


def test_invalid_demo_dataset_raises_system_exit(tmp_path):
    config_path = write_json(tmp_path, {
        "demo_mode": True,
        "demo_dataset": "bogus",
        "business_name": "Demo Company",
        "cloud_provider": "aws",
        "aws": {
            "access_key_id": "",
            "secret_access_key": "",
            "region": "us-east-1"
        },
        "checks": {},
        "report": {
            "format": "html",
            "output_folder": "reports"
        }
    })

    with pytest.raises(SystemExit) as exc:
        load_config(config_path)
    assert "Unsupported demo_dataset" in str(exc.value)


def test_is_check_enabled_defaults_true_when_missing():
    class DummyConfig:
        checks = {}

    assert is_check_enabled(DummyConfig(), "ebs_unattached") is True


def test_is_check_enabled_respects_false():
    class DummyConfig:
        checks = {
            "ebs_unattached": {
                "enabled": False
            }
        }

    assert is_check_enabled(DummyConfig(), "ebs_unattached") is False


def test_get_check_setting_returns_value():
    class DummyConfig:
        checks = {
            "ec2_idle": {
                "cpu_threshold_percent": 5
            }
        }

    assert get_check_setting(DummyConfig(), "ec2_idle", "cpu_threshold_percent", 10) == 5


def test_get_check_setting_returns_default_when_missing():
    class DummyConfig:
        checks = {}

    assert get_check_setting(DummyConfig(), "ec2_idle", "lookback_days", 30) == 30