# tests/test_report_generator.py

import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from models import CheckResult, Finding, ScanReport
from report_generator import generate_html_report


def build_sample_report() -> ScanReport:
    savings_result = CheckResult(
        check_id="ebs_unattached",
        title="Unattached EBS Volumes",
        category="cost_savings",
        findings=[
            Finding(
                resource_id="vol-123",
                resource_name="OldDataDisk",
                resource_type="EBS Volume",
                region="us-east-1",
                reason="Volume is unattached and still billable.",
                recommendation="Delete this volume if the data is no longer needed.",
                estimated_monthly_cost=32.0,
                metadata={"volume_type": "gp3", "size_gb": 400}
            ),
            Finding(
                resource_id="eipalloc-123",
                resource_name="UnusedIP",
                resource_type="Elastic IP",
                region="us-east-1",
                reason="Elastic IP is allocated but not associated with a running resource.",
                recommendation="Release this Elastic IP if it is no longer needed.",
                estimated_monthly_cost=3.65,
                metadata={"public_ip": "3.91.44.10"}
            )
        ],
        notes=["Savings are estimated using standard AWS pricing assumptions."]
    )

    info_result = CheckResult(
        check_id="ec2_stopped",
        title="Stopped EC2 Instances",
        category="informational",
        findings=[
            Finding(
                resource_id="i-123",
                resource_name="OldAppServer",
                resource_type="EC2 Instance",
                region="us-east-1",
                reason="Instance is stopped and may still have attached storage incurring charges.",
                recommendation="Review the instance and attached EBS volumes in the AWS console.",
                estimated_monthly_cost=0.0,
                metadata={"instance_type": "t3.medium", "state": "stopped"}
            )
        ],
        notes=["Stopped instances may still incur EBS storage charges."]
    )

    return ScanReport(
        business_name="Demo Company",
        region="us-east-1",
        demo_mode=True,
        results=[savings_result, info_result]
    )


def build_empty_report() -> ScanReport:
    return ScanReport(
        business_name="Demo Company",
        region="us-east-1",
        demo_mode=True,
        results=[]
    )


def test_generate_html_report_creates_file(tmp_path):
    report = build_sample_report()

    output_file = generate_html_report(report, str(tmp_path))

    assert Path(output_file).exists()
    assert output_file.endswith(".html")


def test_generated_report_contains_business_name(tmp_path):
    report = build_sample_report()

    output_file = generate_html_report(report, str(tmp_path))
    html = Path(output_file).read_text(encoding="utf-8")

    assert "Demo Company" in html


def test_generated_report_contains_total_savings(tmp_path):
    report = build_sample_report()

    output_file = generate_html_report(report, str(tmp_path))
    html = Path(output_file).read_text(encoding="utf-8")

    assert "Total Estimated Monthly Savings" in html
    assert "35.65" in html


def test_generated_report_separates_sections(tmp_path):
    report = build_sample_report()

    output_file = generate_html_report(report, str(tmp_path))
    html = Path(output_file).read_text(encoding="utf-8")

    assert "Cost Savings Findings" in html
    assert "Informational Findings" in html
    assert "Unattached EBS Volumes" in html
    assert "Stopped EC2 Instances" in html


def test_generated_report_contains_resource_details(tmp_path):
    report = build_sample_report()

    output_file = generate_html_report(report, str(tmp_path))
    html = Path(output_file).read_text(encoding="utf-8")

    assert "vol-123" in html
    assert "OldDataDisk" in html
    assert "EBS Volume" in html
    assert "gp3" in html
    assert "400" in html


def test_empty_report_renders_successfully(tmp_path):
    report = build_empty_report()

    output_file = generate_html_report(report, str(tmp_path))
    html = Path(output_file).read_text(encoding="utf-8")

    assert Path(output_file).exists()
    assert "No cost-savings findings were identified." in html
    assert "No informational findings were identified." in html


def test_output_folder_is_created_if_missing(tmp_path):
    report = build_sample_report()
    nested_output = tmp_path / "nested" / "reports"

    output_file = generate_html_report(report, str(nested_output))

    assert Path(output_file).exists()
    assert nested_output.exists()


def test_report_contains_demo_mode_label(tmp_path):
    report = build_sample_report()

    output_file = generate_html_report(report, str(tmp_path))
    html = Path(output_file).read_text(encoding="utf-8")

    assert "DEMO" in html


def test_report_contains_disclaimer(tmp_path):
    report = build_sample_report()

    output_file = generate_html_report(report, str(tmp_path))
    html = Path(output_file).read_text(encoding="utf-8")

    assert "Cost figures are estimates based on standard AWS pricing assumptions." in html
