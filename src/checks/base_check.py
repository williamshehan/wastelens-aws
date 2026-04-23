# src/checks/base_check.py

import logging
from abc import ABC, abstractmethod
from models import AppConfig, CheckResult

logger = logging.getLogger("aws_waste_finder")


class BaseCheck(ABC):
    """
    Abstract base class for all AWS Waste Finder checks.

    Every check must inherit from this class and implement the run() method.

    Contract:
      - run() always receives an AppConfig object
      - run() always returns a CheckResult object
      - run() must never raise an unhandled exception
      - If a check fails, it returns an empty CheckResult with a note explaining why

    This guarantees the orchestrator can call any check identically
    and always receive a usable result.

    To add a new check:
      1. Create a new file in src/checks/
      2. Inherit from BaseCheck
      3. Set check_id, title, category as class attributes
      4. Implement the run() method
      5. Register the check in the orchestrator
    """

    # Every subclass must define these
    check_id: str = ""
    title: str = ""
    category: str = "cost_savings"

    @abstractmethod
    def run(self, config: AppConfig) -> CheckResult:
        """
        Executes the check and returns a standardized result.

        Args:
            config: Loaded AppConfig object containing all settings.

        Returns:
            CheckResult containing all findings from this check.
        """
        pass

    def build_empty_result(self, note: str = "") -> CheckResult:
        """
        Returns an empty CheckResult with an optional explanatory note.

        Used when:
          - A check is skipped
          - A check encounters a recoverable error
          - A check finds nothing to report

        Args:
            note: Optional message explaining why the result is empty.

        Returns:
            Empty CheckResult with no findings.
        """
        notes = [note] if note else []
        return CheckResult(
            check_id=self.check_id,
            title=self.title,
            category=self.category,
            findings=[],
            notes=notes
        )

    def safe_run(self, config: AppConfig) -> CheckResult:
        """
        Wraps run() with top-level error handling.

        The orchestrator calls safe_run() instead of run() directly.
        This ensures a single failing check never crashes the full scan.

        If run() raises any exception, safe_run() logs the error and
        returns an empty CheckResult with a user-readable note.

        Args:
            config: Loaded AppConfig object.

        Returns:
            CheckResult — either from run() or an empty fallback result.
        """
        logger.debug(f"Starting check: {self.check_id}")
        try:
            result = self.run(config)
            logger.debug(
                f"Check complete: {self.check_id} | "
                f"findings={result.resource_count} | "
                f"savings=${result.estimated_monthly_savings:.2f}"
            )
            return result
        except Exception as e:
            logger.error(
                f"Check failed: {self.check_id}\n"
                f"Error: {e}\n"
                "This check was skipped. Other checks will continue."
            )
            return self.build_empty_result(
                note=f"This check could not be completed. Error: {e}"
            )