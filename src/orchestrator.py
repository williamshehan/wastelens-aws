from checks.ebs_unattached import EBSUnattachedCheck
from checks.eip_unused import EIPUnusedCheck
from checks.ec2_stopped import EC2StoppedCheck
from config_loader import is_check_enabled
from models import ScanReport


ALL_CHECKS = [
    EBSUnattachedCheck(),
    EIPUnusedCheck(),
    EC2StoppedCheck(),
]


def run_checks(config):
    results = []

    for check in ALL_CHECKS:
        if not is_check_enabled(config, check.check_id):
            continue

        result = check.safe_run(config)
        results.append(result)

    report = ScanReport(
        business_name=config.business_name,
        region=config.aws.region,
        demo_mode=config.demo_mode,
        results=results,
    )

    return report