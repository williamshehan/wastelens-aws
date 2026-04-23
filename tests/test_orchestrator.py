from orchestrator import ALL_CHECKS, run_checks
from models import AppConfig, AWSConfig, ReportConfig


def make_config(checks=None, demo_mode=True):
    if checks is None:
        checks = {
            "ebs_unattached": {"enabled": True},
            "eip_unused": {"enabled": True},
            "ec2_stopped": {"enabled": True},
        }

    return AppConfig(
        demo_mode=demo_mode,
        business_name="Demo Company",
        cloud_provider="aws",
        aws=AWSConfig(
            access_key_id="",
            secret_access_key="",
            region="us-east-1",
        ),
        report=ReportConfig(
            format="html",
            output_folder="reports",
        ),
        checks=checks,
    )


def test_all_checks_registry_order_is_stable():
    check_ids = [check.check_id for check in ALL_CHECKS]
    assert check_ids == [
        "ebs_unattached",
        "eip_unused",
        "ec2_stopped",
    ]


def test_run_checks_returns_scan_report_with_all_enabled_checks():
    config = make_config()

    report = run_checks(config)

    result_ids = [result.check_id for result in report.results]
    assert result_ids == [
        "ebs_unattached",
        "eip_unused",
        "ec2_stopped",
    ]
    assert report.business_name == "Demo Company"
    assert report.region == "us-east-1"
    assert report.demo_mode is True


def test_run_checks_skips_disabled_checks():
    config = make_config(
        checks={
            "ebs_unattached": {"enabled": True},
            "eip_unused": {"enabled": False},
            "ec2_stopped": {"enabled": True},
        }
    )

    report = run_checks(config)

    result_ids = [result.check_id for result in report.results]
    assert result_ids == [
        "ebs_unattached",
        "ec2_stopped",
    ]


def test_run_checks_handles_all_checks_disabled():
    config = make_config(
        checks={
            "ebs_unattached": {"enabled": False},
            "eip_unused": {"enabled": False},
            "ec2_stopped": {"enabled": False},
        }
    )

    report = run_checks(config)

    assert report.results == []
    assert report.cost_savings_results == []
    assert report.informational_results == []
    assert report.total_estimated_savings == 0


def test_run_checks_uses_safe_run(monkeypatch):
    config = make_config()

    calls = []

    def fake_safe_run(self, passed_config):
        calls.append((self.check_id, passed_config))
        return self.build_empty_result()

    monkeypatch.setattr(type(ALL_CHECKS[0]), "safe_run", fake_safe_run)
    monkeypatch.setattr(type(ALL_CHECKS[1]), "safe_run", fake_safe_run)
    monkeypatch.setattr(type(ALL_CHECKS[2]), "safe_run", fake_safe_run)

    report = run_checks(config)

    assert [call[0] for call in calls] == [
        "ebs_unattached",
        "eip_unused",
        "ec2_stopped",
    ]
    assert all(call[1] is config for call in calls)
    assert [result.check_id for result in report.results] == [
        "ebs_unattached",
        "eip_unused",
        "ec2_stopped",
    ]