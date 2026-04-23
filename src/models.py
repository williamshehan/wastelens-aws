# src/models.py

from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional


# ---------------------------------------------------------------------------
# Config Models
# ---------------------------------------------------------------------------

@dataclass
class AWSConfig:
    """Holds AWS connection settings."""
    access_key_id: str = ""
    secret_access_key: str = ""
    region: str = "us-east-1"


@dataclass
class ReportConfig:
    """Holds report output settings."""
    format: str = "html"
    output_folder: str = "reports"


@dataclass
class AppConfig:
    """
    Top-level application config.
    This is the single object passed around the app.
    """
    demo_mode: bool = True
    business_name: str = "Demo Company"
    cloud_provider: str = "aws"
    aws: AWSConfig = field(default_factory=AWSConfig)
    report: ReportConfig = field(default_factory=ReportConfig)
    checks: Dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Result Models
# ---------------------------------------------------------------------------

@dataclass
class Finding:
    """
    Represents a single wasteful or notable resource found during a check.

    Every check produces zero or more Finding objects.
    Missing names or tags must not prevent a Finding from being created.
    """
    resource_id: str
    resource_type: str
    region: str
    reason: str
    recommendation: str
    resource_name: str = "Unnamed"
    estimated_monthly_cost: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Returns Finding as a plain dictionary for serialization."""
        return {
            "resource_id": self.resource_id,
            "resource_name": self.resource_name,
            "resource_type": self.resource_type,
            "region": self.region,
            "estimated_monthly_cost": self.estimated_monthly_cost,
            "reason": self.reason,
            "recommendation": self.recommendation,
            "metadata": self.metadata
        }


@dataclass
class CheckResult:
    """
    Standardized result returned by every check.

    Categories:
      cost_savings   - findings that represent direct billable waste
      informational  - findings worth reviewing but not direct cost leaks

    All checks must return this exact shape regardless of what they scan.
    This allows the orchestrator and report generator to handle all checks
    identically without custom logic per check.
    """
    check_id: str
    title: str
    category: str                        # "cost_savings" or "informational"
    findings: List[Finding] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)

    @property
    def resource_count(self) -> int:
        """Returns number of findings."""
        return len(self.findings)

    @property
    def estimated_monthly_savings(self) -> float:
        """
        Returns total estimated monthly savings across all findings.
        Informational checks will naturally return 0.0 if no costs are set.
        """
        return round(sum(f.estimated_monthly_cost for f in self.findings), 2)

    def to_dict(self) -> Dict[str, Any]:
        """Returns CheckResult as a plain dictionary for serialization."""
        return {
            "check_id": self.check_id,
            "title": self.title,
            "category": self.category,
            "resource_count": self.resource_count,
            "estimated_monthly_savings": self.estimated_monthly_savings,
            "findings": [f.to_dict() for f in self.findings],
            "notes": self.notes
        }


# ---------------------------------------------------------------------------
# Report Model
# ---------------------------------------------------------------------------

@dataclass
class ScanReport:
    """
    Top-level report produced by the orchestrator.
    Contains all CheckResults grouped by category.
    """
    business_name: str
    region: str
    demo_mode: bool
    results: List[CheckResult] = field(default_factory=list)

    @property
    def cost_savings_results(self) -> List[CheckResult]:
        """Returns only cost_savings category results."""
        return [r for r in self.results if r.category == "cost_savings"]

    @property
    def informational_results(self) -> List[CheckResult]:
        """Returns only informational category results."""
        return [r for r in self.results if r.category == "informational"]

    @property
    def total_estimated_savings(self) -> float:
        """Returns total estimated monthly savings across all checks."""
        return round(sum(r.estimated_monthly_savings for r in self.results), 2)

    def to_dict(self) -> Dict[str, Any]:
        """Returns ScanReport as a plain dictionary for serialization."""
        return {
            "business_name": self.business_name,
            "region": self.region,
            "demo_mode": self.demo_mode,
            "total_estimated_savings": self.total_estimated_savings,
            "results": [r.to_dict() for r in self.results]
        }