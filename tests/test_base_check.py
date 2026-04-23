# tests/test_base_check.py

import os
import sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from checks.base_check import BaseCheck
from models import AppConfig, CheckResult, Finding


# ---------------------------------------------------------------------------
# Minimal concrete implementations for testing
# ---------------------------------------------------------------------------

class PassingCheck(BaseCheck):
    """A check that succeeds and returns one finding."""
    check_id = "passing_check"
    title = "Passing Check"
    category = "cost_savings"

    def run(self, config: AppConfig) -> CheckResult:
        finding = Finding(
            resource_id="vol-123",
            resource_type="EBS Volume",
            region="us-east-1",
            reason="Unattached",
            recommendation="Delete if not needed",
            estimated_monthly_cost=40.0
        )
        return CheckResult(
            check_id=self.check_id,
            title=self.title,
            category=self.category,
            findings=[finding],
            notes=["Savings are estimated."]
        )


class EmptyCheck(BaseCheck):
    """A check that succeeds but finds nothing."""
    check_id = "empty_check"
    title = "Empty Check"
    category = "cost_savings"

    def run(self, config: AppConfig) -> CheckResult:
        return self.build_empty_result()


class FailingCheck(BaseCheck):
    """A check that raises an exception during run()."""
    check_id = "failing_check"
    title = "Failing Check"
    category = "cost_savings"

    def run(self, config: AppConfig) -> CheckResult:
        raise RuntimeError("Simulated AWS connection failure")


class InformationalCheck(BaseCheck):
    """A check in the informational category."""
    check_id = "info_check"
    title = "Informational Check"
    category = "informational"

    def run(self, config: AppConfig) -> CheckResult:
        finding = Finding(
            resource_id="i-456",
            resource_type="EC2 Instance",
            region="us-east-1",
            reason="Instance is stopped",
            recommendation="Review if still needed"
        )
        return CheckResult(
            check_id=self.check_id,
            title=self.title,
            category=self.category,
            findings=[finding]
        )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_config(demo_mode: bool = True) -> AppConfig:
    return AppConfig(demo_mode=demo_mode)


# ---------------------------------------------------------------------------
# Tests — BaseCheck cannot be instantiated directly
# ---------------------------------------------------------------------------

def test_base_check_cannot_be_instantiated():
    """BaseCheck is abstract and cannot be used directly."""
    with pytest.raises(TypeError):
        BaseCheck()


# ---------------------------------------------------------------------------
# Tests — PassingCheck via safe_run
# ---------------------------------------------------------------------------

def test_passing_check_returns_check_result():
    """safe_run returns a CheckResult on success."""
    check = PassingCheck()
    result = check.safe_run(make_config())
    assert isinstance(result, CheckResult)


def test_passing_check_has_correct_check_id():
    """safe_run result has correct check_id."""
    check = PassingCheck()
    result = check.safe_run(make_config())
    assert result.check_id == "passing_check"


def test_passing_check_has_one_finding():
    """safe_run result contains one finding."""
    check = PassingCheck()
    result = check.safe_run(make_config())
    assert result.resource_count == 1


def test_passing_check_savings_calculated():
    """safe_run result has correct estimated savings."""
    check = PassingCheck()
    result = check.safe_run(make_config())
    assert result.estimated_monthly_savings == 40.0


def test_passing_check_has_notes():
    """safe_run result preserves notes."""
    check = PassingCheck()
    result = check.safe_run(make_config())
    assert len(result.notes) == 1
    assert "estimated" in result.notes[0].lower()


# ---------------------------------------------------------------------------
# Tests — EmptyCheck
# ---------------------------------------------------------------------------

def test_empty_check_returns_zero_findings():
    """A check that finds nothing returns resource_count of 0."""
    check = EmptyCheck()
    result = check.safe_run(make_config())
    assert result.resource_count == 0


def test_empty_check_returns_zero_savings():
    """A check that finds nothing returns savings of 0.0."""
    check = EmptyCheck()
    result = check.safe_run(make_config())
    assert result.estimated_monthly_savings == 0.0


def test_empty_check_notes_empty_by_default():
    """build_empty_result with no note produces empty notes list."""
    check = EmptyCheck()
    result = check.safe_run(make_config())
    assert result.notes == []


def test_build_empty_result_with_note():
    """build_empty_result with a note includes that note."""
    check = EmptyCheck()
    result = check.build_empty_result(note="Nothing found.")
    assert result.notes == ["Nothing found."]


# ---------------------------------------------------------------------------
# Tests — FailingCheck
# ---------------------------------------------------------------------------

def test_failing_check_does_not_raise():
    """safe_run catches exceptions and does not propagate them."""
    check = FailingCheck()
    result = check.safe_run(make_config())
    assert isinstance(result, CheckResult)


def test_failing_check_returns_empty_findings():
    """safe_run fallback result has no findings."""
    check = FailingCheck()
    result = check.safe_run(make_config())
    assert result.resource_count == 0


def test_failing_check_note_contains_error():
    """safe_run fallback result note mentions the error."""
    check = FailingCheck()
    result = check.safe_run(make_config())
    assert len(result.notes) == 1
    assert "could not be completed" in result.notes[0]


def test_failing_check_preserves_check_id():
    """safe_run fallback result still has correct check_id."""
    check = FailingCheck()
    result = check.safe_run(make_config())
    assert result.check_id == "failing_check"


# ---------------------------------------------------------------------------
# Tests — InformationalCheck
# ---------------------------------------------------------------------------

def test_informational_check_category():
    """Informational check returns correct category."""
    check = InformationalCheck()
    result = check.safe_run(make_config())
    assert result.category == "informational"


def test_informational_check_zero_savings():
    """Informational check with no costs returns 0.0 savings."""
    check = InformationalCheck()
    result = check.safe_run(make_config())
    assert result.estimated_monthly_savings == 0.0


def test_informational_check_has_finding():
    """Informational check returns its finding correctly."""
    check = InformationalCheck()
    result = check.safe_run(make_config())
    assert result.resource_count == 1
    assert result.findings[0].resource_id == "i-456"