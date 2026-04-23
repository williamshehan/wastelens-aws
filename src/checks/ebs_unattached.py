# src/checks/ebs_unattached.py

import logging
import boto3

from checks.base_check import BaseCheck
from demo_data_loader import load_demo_check_data
from models import AppConfig, CheckResult, Finding
from pricing import estimate_ebs_monthly_cost

logger = logging.getLogger("aws_waste_finder")


class EBSUnattachedCheck(BaseCheck):
    """
    Finds EBS volumes that are not attached to any EC2 instance.

    These volumes are in 'available' state, meaning AWS is billing
    for them every month even though nothing is using them.

    Category: cost_savings
    Estimated cost: based on volume type and size
    """

    check_id = "ebs_unattached"
    title = "Unattached EBS Volumes"
    category = "cost_savings"

    def run(self, config: AppConfig) -> CheckResult:
        """
        Scans for unattached EBS volumes.

        In demo mode: loads findings from demo JSON data.
        In live mode: calls AWS EC2 API to find available volumes.

        Args:
            config: Loaded AppConfig object.

        Returns:
            CheckResult with one Finding per unattached volume.
        """
        if config.demo_mode:
            return self._run_demo(config)
        return self._run_live(config)

    def _run_demo(self, config: AppConfig) -> CheckResult:
        """Loads demo findings from JSON-backed demo data."""
        logger.debug("EBS check running in demo mode.")

        dataset = getattr(config, "demo_dataset", "full")
        demo_payload = load_demo_check_data(self.check_id, dataset)

        findings = []
        for item in demo_payload.get("findings", []):
            findings.append(Finding(
                resource_id=item.get("resource_id", "unknown"),
                resource_name=item.get("resource_name", "Unnamed"),
                resource_type=item.get("resource_type", "EBS Volume"),
                region=item.get("region", config.aws.region),
                reason=item.get("reason", "Volume is unattached and still billable."),
                recommendation=item.get(
                    "recommendation",
                    "Delete this volume if the data is no longer needed."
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
        """Calls AWS EC2 API to find unattached volumes."""
        logger.debug(f"EBS check running in live mode. Region: {config.aws.region}")

        session = boto3.Session(
            aws_access_key_id=config.aws.access_key_id,
            aws_secret_access_key=config.aws.secret_access_key,
            region_name=config.aws.region
        )
        ec2 = session.client("ec2")

        response = ec2.describe_volumes(
            Filters=[{"Name": "status", "Values": ["available"]}]
        )

        findings = []
        for volume in response.get("Volumes", []):
            volume_id = volume.get("VolumeId", "unknown")
            volume_type = volume.get("VolumeType", "gp2")
            size_gb = volume.get("Size", 0)
            name = self._extract_name_tag(volume.get("Tags", []))
            monthly_cost = estimate_ebs_monthly_cost(volume_type, size_gb)

            findings.append(Finding(
                resource_id=volume_id,
                resource_name=name,
                resource_type="EBS Volume",
                region=config.aws.region,
                reason="Volume is unattached and still billable.",
                recommendation="Delete this volume if the data is no longer needed.",
                estimated_monthly_cost=monthly_cost,
                metadata={
                    "volume_type": volume_type,
                    "size_gb": size_gb
                }
            ))

            logger.debug(
                f"Found unattached volume: {volume_id} | "
                f"type={volume_type} | size={size_gb}GB | "
                f"est. cost=${monthly_cost}/mo"
            )

        logger.info(f"EBS check complete. Found {len(findings)} unattached volume(s).")

        return CheckResult(
            check_id=self.check_id,
            title=self.title,
            category=self.category,
            findings=findings,
            notes=[
                "Savings are estimated using standard AWS pricing assumptions.",
                "Verify each volume before deleting to avoid data loss."
            ]
        )

    def _extract_name_tag(self, tags: list) -> str:
        """
        Extracts the Name tag value from an AWS tags list.

        Args:
            tags: List of AWS tag dicts e.g. [{"Key": "Name", "Value": "MyDisk"}]

        Returns:
            Name value if found, otherwise "Unnamed".
        """
        for tag in tags:
            if tag.get("Key") == "Name":
                return tag.get("Value", "Unnamed")
        return "Unnamed"