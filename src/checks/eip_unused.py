# src/checks/eip_unused.py

import logging
import boto3

from checks.base_check import BaseCheck
from demo_data_loader import load_demo_check_data
from models import AppConfig, CheckResult, Finding
from pricing import estimate_eip_monthly_cost

logger = logging.getLogger("aws_waste_finder")


class EIPUnusedCheck(BaseCheck):
    """
    Finds Elastic IPs that are allocated but not associated.

    Category: cost_savings
    Estimated cost: flat monthly estimate per unused EIP
    """

    check_id = "eip_unused"
    title = "Unused Elastic IPs"
    category = "cost_savings"

    def run(self, config: AppConfig) -> CheckResult:
        """
        Scans for unused Elastic IPs.

        In demo mode: loads findings from demo JSON data.
        In live mode: calls AWS EC2 API to find unassociated EIPs.

        Args:
            config: Loaded AppConfig object.

        Returns:
            CheckResult with one Finding per unused Elastic IP.
        """
        if config.demo_mode:
            return self._run_demo(config)
        return self._run_live(config)

    def _run_demo(self, config: AppConfig) -> CheckResult:
        """Loads demo findings from JSON-backed demo data."""
        logger.debug("EIP check running in demo mode.")

        dataset = getattr(config, "demo_dataset", "full")
        demo_payload = load_demo_check_data(self.check_id, dataset)

        findings = []
        for item in demo_payload.get("findings", []):
            findings.append(Finding(
                resource_id=item.get("resource_id", "unknown"),
                resource_name=item.get("resource_name", "Unnamed"),
                resource_type=item.get("resource_type", "Elastic IP"),
                region=item.get("region", config.aws.region),
                reason=item.get(
                    "reason",
                    "Elastic IP is allocated but not associated with a running resource."
                ),
                recommendation=item.get(
                    "recommendation",
                    "Release this Elastic IP if it is no longer needed."
                ),
                estimated_monthly_cost=float(item.get("estimated_monthly_cost", 0.0)),
                metadata=item.get("metadata", {}) or {}
            ))

        return CheckResult(
            check_id=self.check_id,
            title=self.title,
            category=self.category,
            findings=findings,
            notes=demo_payload.get("notes", [])
        )

    def _run_live(self, config: AppConfig) -> CheckResult:
        """Calls AWS EC2 API to find unused Elastic IPs."""
        logger.debug(f"EIP check running in live mode. Region: {config.aws.region}")

        session = boto3.Session(
            aws_access_key_id=config.aws.access_key_id,
            aws_secret_access_key=config.aws.secret_access_key,
            region_name=config.aws.region
        )
        ec2 = session.client("ec2")

        response = ec2.describe_addresses()

        findings = []
        for address in response.get("Addresses", []):
            if "AssociationId" in address:
                continue

            allocation_id = address.get("AllocationId", "unknown")
            public_ip = address.get("PublicIp", "")
            name = self._extract_name_tag(address.get("Tags", []))
            monthly_cost = estimate_eip_monthly_cost()

            findings.append(Finding(
                resource_id=allocation_id,
                resource_name=name,
                resource_type="Elastic IP",
                region=config.aws.region,
                reason="Elastic IP is allocated but not associated with a running resource.",
                recommendation="Release this Elastic IP if it is no longer needed.",
                estimated_monthly_cost=monthly_cost,
                metadata={
                    "public_ip": public_ip
                }
            ))

            logger.debug(
                f"Found unused EIP: {allocation_id} | "
                f"public_ip={public_ip} | est. cost=${monthly_cost}/mo"
            )

        logger.info(f"EIP check complete. Found {len(findings)} unused Elastic IP(s).")

        return CheckResult(
            check_id=self.check_id,
            title=self.title,
            category=self.category,
            findings=findings,
            notes=[
                "Elastic IP savings are estimated using standard AWS pricing assumptions."
            ]
        )

    def _extract_name_tag(self, tags: list) -> str:
        """
        Extracts the Name tag value from an AWS tags list.

        Args:
            tags: List of AWS tag dicts

        Returns:
            Name value if found, otherwise "Unnamed".
        """
        for tag in tags:
            if tag.get("Key") == "Name":
                return tag.get("Value", "Unnamed")
        return "Unnamed"