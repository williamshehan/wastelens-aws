# tests/test_models.py

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from models import Finding, CheckResult, ScanReport


# ---------------------------------------------------------------------------
# Finding Tests
# ---------------------------------------------------------------------------

def test_finding_defaults():
    """Finding uses safe defaults for optional fields."""
    f = Finding(
        resource_id="vol-123",
        resource_type="EBS Volume",
        region="us-east-1",
        reason="Unattached",
        recommendation="Delete if not needed"
    )
    assert f.resource_name == "Unnamed"
    assert f.estimated_monthly_cost == 0.0
    assert f.metadata == {}


def test_finding_to_dict():
    """Finding.to_dict() returns all expected keys."""
    f = Finding(
        resource_id="vol-123",
        resource_name="MyDisk",
        resource_type="EBS Volume",
        region="us-east-1",
        reason="Unattached",
        recommendation="Delete if not needed",
        estimated_monthly_cost=40.0,
        metadata={"size_gb": 400}
    )
    d = f.to_dict()
    assert d["resource_id"] == "vol-123"
    assert d["resource_name"] == "MyDisk"
    assert d["resource_type"] == "EBS Volume"
    assert d["region"] == "us-east-1"
    assert d["estimated_monthly_cost"] == 40.0
    assert d["reason"] == "Unattached"
    assert d["recommendation"] == "Delete if not needed"
    assert d["metadata"]["size_gb"] == 400


def test_finding_missing_name_does_not_break():
    """Finding with no name still creates successfully."""
    f = Finding(
        resource_id="eip-456",
        resource_type="Elastic IP",
        region="us-east-1",
        reason="Not associated",
        recommendation="Release if not needed"
    )
    assert f.resource_name == "Unnamed"


# ---------------------------------------------------------------------------
# CheckResult Tests
# ---------------------------------------------------------------------------

def test_check_result_empty_findings():
    """CheckResult with no findings has zero count and zero savings."""
    result = CheckResult(
        check_id="ebs_unattached",
        title="Unattached EBS Volumes",
        category="cost_savings"
    )
    assert result.resource_count == 0
    assert result.estimated_monthly_savings == 0.0


def test_check_result_resource_count():
    """CheckResult resource_count matches number of findings."""
    findings = [
        Finding("vol-1", "EBS Volume", "us-east-1", "Unattached", "Delete"),
        Finding("vol-2", "EBS Volume", "us-east-1", "Unattached", "Delete")
    ]
    result = CheckResult(
        check_id="ebs_unattached",
        title="Unattached EBS Volumes",
        category="cost_savings",
        findings=findings
    )
    assert result.resource_count == 2


def test_check_result_estimated_savings():
    """CheckResult estimated_monthly_savings sums all findings."""
    findings = [
        Finding("vol-1", "EBS Volume", "us-east-1", "Unattached", "Delete",
                estimated_monthly_cost=40.0),
        Finding("vol-2", "EBS Volume", "us-east-1", "Unattached", "Delete",
                estimated_monthly_cost=25.0)
    ]
    result = CheckResult(
        check_id="ebs_unattached",
        title="Unattached EBS Volumes",
        category="cost_savings",
        findings=findings
    )
    assert result.estimated_monthly_savings == 65.0


def test_check_result_informational_savings_zero():
    """Informational check with no costs returns 0.0 savings."""
    findings = [
        Finding("i-123", "EC2 Instance", "us-east-1", "Stopped", "Review")
    ]
    result = CheckResult(
        check_id="ec2_stopped",
        title="Stopped EC2 Instances",
        category="informational",
        findings=findings
    )
    assert result.estimated_monthly_savings == 0.0


def test_check_result_to_dict():
    """CheckResult.to_dict() returns all expected keys."""
    result = CheckResult(
        check_id="ebs_unattached",
        title="Unattached EBS Volumes",
        category="cost_savings",
        notes=["Savings are estimated."]
    )
    d = result.to_dict()
    assert d["check_id"] == "ebs_unattached"
    assert d["title"] == "Unattached EBS Volumes"
    assert d["category"] == "cost_savings"
    assert d["resource_count"] == 0
    assert d["estimated_monthly_savings"] == 0.0
    assert d["findings"] == []
    assert d["notes"] == ["Savings are estimated."]


# ---------------------------------------------------------------------------
# ScanReport Tests
# ---------------------------------------------------------------------------

def test_scan_report_separates_categories():
    """ScanReport correctly separates cost_savings and informational results."""
    r1 = CheckResult("ebs_unattached", "Unattached EBS", "cost_savings")
    r2 = CheckResult("eip_unused", "Unused EIPs", "cost_savings")
    r3 = CheckResult("ec2_stopped", "Stopped EC2", "informational")

    report = ScanReport(
        business_name="Test Co",
        region="us-east-1",
        demo_mode=True,
        results=[r1, r2, r3]
    )
    assert len(report.cost_savings_results) == 2
    assert len(report.informational_results) == 1


def test_scan_report_total_savings():
    """ScanReport total_estimated_savings sums across all checks."""
    r1 = CheckResult(
        check_id="ebs_unattached",
        title="Unattached EBS",
        category="cost_savings",
        findings=[
            Finding("vol-1", "EBS Volume", "us-east-1", "Unattached", "Delete",
                    estimated_monthly_cost=40.0)
        ]
    )
    r2 = CheckResult(
        check_id="eip_unused",
        title="Unused EIPs",
        category="cost_savings",
        findings=[
            Finding("eip-1", "Elastic IP", "us-east-1", "Not associated", "Release",
                    estimated_monthly_cost=3.65)
        ]
    )
    report = ScanReport(
        business_name="Test Co",
        region="us-east-1",
        demo_mode=True,
        results=[r1, r2]
    )
    assert report.total_estimated_savings == 43.65


def test_scan_report_to_dict():
    """ScanReport.to_dict() contains all expected top-level keys."""
    report = ScanReport(
        business_name="Test Co",
        region="us-east-1",
        demo_mode=True,
        results=[]
    )
    d = report.to_dict()
    assert d["business_name"] == "Test Co"
    assert d["region"] == "us-east-1"
    assert d["demo_mode"] is True
    assert d["total_estimated_savings"] == 0.0
    assert d["results"] == []