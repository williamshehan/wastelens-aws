# src/config_loader.py

import json
import os
import sys

from models import AppConfig, AWSConfig, ReportConfig


def load_config(config_path: str) -> AppConfig:
    """
    Loads application configuration from JSON file.

    Validates required fields and returns an AppConfig object.
    In demo mode, AWS credentials are not required.
    In live mode, AWS credentials must be present.

    Args:
        config_path: Path to config.json

    Returns:
        AppConfig object

    Raises:
        SystemExit: On missing file, invalid JSON, or invalid config
    """
    if not os.path.exists(config_path):
        raise SystemExit(
            f"Configuration file not found: {config_path}\n"
            f"Create config.json in the project root and try again."
        )

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except json.JSONDecodeError as exc:
        raise SystemExit(
            f"Invalid JSON in configuration file: {config_path}\n"
            f"Details: {exc}"
        )
    except OSError as exc:
        raise SystemExit(
            f"Could not read configuration file: {config_path}\n"
            f"Details: {exc}"
        )

    demo_mode = bool(raw.get("demo_mode", False))
    demo_dataset = str(raw.get("demo_dataset", "full")).strip().lower() or "full"
    business_name = str(raw.get("business_name", "Unknown Business")).strip() or "Unknown Business"
    cloud_provider = str(raw.get("cloud_provider", "aws")).strip().lower() or "aws"

    aws_raw = raw.get("aws", {}) or {}
    report_raw = raw.get("report", {}) or {}
    checks_raw = raw.get("checks", {}) or {}

    aws_config = AWSConfig(
        access_key_id=str(aws_raw.get("access_key_id", "")).strip(),
        secret_access_key=str(aws_raw.get("secret_access_key", "")).strip(),
        region=str(aws_raw.get("region", "us-east-1")).strip() or "us-east-1"
    )

    report_config = ReportConfig(
        format=str(report_raw.get("format", "html")).strip().lower() or "html",
        output_folder=str(report_raw.get("output_folder", "reports")).strip() or "reports"
    )

    if cloud_provider != "aws":
        raise SystemExit(
            f"Unsupported cloud_provider: {cloud_provider}\n"
            f"This MVP currently supports only 'aws'."
        )

    if report_config.format != "html":
        raise SystemExit(
            f"Unsupported report format: {report_config.format}\n"
            f"This MVP currently supports only 'html'."
        )

    if demo_dataset not in {"full", "empty", "partial"}:
        raise SystemExit(
            f"Unsupported demo_dataset: {demo_dataset}\n"
            f"Expected one of: full, empty, partial"
        )

    if not demo_mode:
        if not aws_config.access_key_id:
            raise SystemExit(
                "AWS access_key_id is required when demo_mode is false.\n"
                "Add your AWS credentials to config.json or enable demo_mode."
            )
        if not aws_config.secret_access_key:
            raise SystemExit(
                "AWS secret_access_key is required when demo_mode is false.\n"
                "Add your AWS credentials to config.json or enable demo_mode."
            )
        if not aws_config.region:
            raise SystemExit(
                "AWS region is required when demo_mode is false.\n"
                "Set aws.region in config.json."
            )

    config = AppConfig(
        demo_mode=demo_mode,
        business_name=business_name,
        cloud_provider=cloud_provider,
        aws=aws_config,
        report=report_config,
        checks=checks_raw
    )

    setattr(config, "demo_dataset", demo_dataset)

    return config


def is_check_enabled(config: AppConfig, check_id: str) -> bool:
    """
    Returns whether a check is enabled in config.

    Defaults to True if the check is not listed.

    Args:
        config: AppConfig object
        check_id: Check identifier

    Returns:
        True if enabled, else False
    """
    check_settings = config.checks.get(check_id, {})
    return bool(check_settings.get("enabled", True))


def get_check_setting(config: AppConfig, check_id: str, key: str, default=None):
    """
    Returns a specific setting for a check from config.

    Args:
        config: AppConfig object
        check_id: Check identifier
        key: Setting name
        default: Value to return if missing

    Returns:
        Setting value or default
    """
    check_settings = config.checks.get(check_id, {})
    return check_settings.get(key, default)