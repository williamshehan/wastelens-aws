# src/checks/ec2_stopped.py

import logging
import boto3

from checks.base_check import BaseCheck
from demo_data_loader import load_demo_check_data
from models import AppConfig, CheckResult, Finding

logger = logging.getLogger("aws_waste_finder")

_STOPPED_NOTE = "Stopped instances may still incur EBS storage charges."
_FINDING_RECOMMENDATION = "Review the instance and attached EBS volumes in the AWS console."


class EC2StoppedCheck(BaseCheck):
    """
    Finds stopped EC2 instances for informational review.

    Category: informational
    Estimated cost: always 0.0 in MVP
    """

    check_id = "ec2_stopped"
    title = "Stopped EC2 Instances"
    category = "informational"

    def run(self, config: AppConfig) -> CheckResult:
        """
        Scans for stopped EC2 instances.

        In demo mode: loads findings from demo JSON data.
        In live mode: calls AWS EC2 API to find stopped instances.

        Args:
            config: Loaded AppConfig object.

        Returns:
            CheckResult with one Finding per stopped instance.
        """
        if config.demo_mode:
            return self._run_demo(config)
        return self._run_live(config)

    def _run_demo(self, config: AppConfig) -> CheckResult:
        """Loads demo findings from JSON-backed demo data."""
        logger.debug("EC2 stopped check running in demo mode.")

        dataset = getattr(config, "demo_dataset", "full")
        demo_payload = load_demo_check_data(self.check_id, dataset)

        findings = []
        for item in demo_payload.get("findings", []):
            findings.append(Finding(
                resource_id=item.get("resource_id", "unknown"),
                resource_name=item.get("resource_name", "Unnamed"),
                resource_type=item.get("resource_type", "EC2 Instance"),
                region=item.get("region", config.aws.region),
                reason=item.get(
                    "reason",
                    "Instance is stopped and may still have attached storage incurring charges."
                ),
                recommendation=item.get(
                    "recommendation",
                    _FINDING_RECOMMENDATION
                ),
                estimated_monthly_cost=float(item.get("estimated_monthly_cost", 0.0)),
                metadata=item.get("metadata", {}) or {}
            ))

        return CheckResult(
            check_id=self.check_id,
            title=self.title,
            category=self.category,
            findings=findings,
            notes=demo_payload.get("notes", [_STOPPED_NOTE])
        )

    def _run_live(self, config: AppConfig) -> CheckResult:
        """Calls AWS EC2 API to find stopped instances."""
        logger.debug(f"EC2 stopped check running in live mode. Region: {config.aws.region}")

        session = boto3.Session(
            aws_access_key_id=config.aws.access_key_id,
            aws_secret_access_key=config.aws.secret_access_key,
            region_name=config.aws.region
        )
        ec2 = session.client("ec2")

        response = ec2.describe_instances(
            Filters=[{"Name": "instance-state-name", "Values": ["stopped"]}]
        )

        findings = []
        for reservation in response.get("Reservations", []):
            for instance in reservation.get("Instances", []):
                instance_id = instance.get("InstanceId", "unknown")
                instance_type = instance.get("InstanceType", "unknown")
                state = instance.get("State", {}).get("Name", "unknown")
                name = self._extract_name_tag(instance.get("Tags", []))

                findings.append(Finding(
                    resource_id=instance_id,
                    resource_name=name,
                    resource_type="EC2 Instance",
                    region=config.aws.region,
                    reason="Instance is stopped and may still have attached storage incurring charges.",
                    recommendation=_FINDING_RECOMMENDATION,
                    estimated_monthly_cost=0.0,
                    metadata={
                        "instance_type": instance_type,
                        "state": state
                    }
                ))

                logger.debug(
                    f"Found stopped instance: {instance_id} | "
                    f"type={instance_type} | state={state}"
                )

        logger.info(f"EC2 stopped check complete. Found {len(findings)} stopped instance(s).")

        return CheckResult(
            check_id=self.check_id,
            title=self.title,
            category=self.category,
            findings=findings,
            notes=[_STOPPED_NOTE]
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