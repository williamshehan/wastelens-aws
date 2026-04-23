# src/pricing.py

# ---------------------------------------------------------------------------
# Pricing assumptions for MVP cost estimates.
#
# These are based on standard AWS us-east-1 on-demand pricing.
# They are intentionally simple and clearly labeled as estimates.
# A future version can replace these with live API calls.
# ---------------------------------------------------------------------------

# EBS volume pricing per GB per month (USD)
# Source: AWS EBS pricing page (us-east-1 approximate values)
EBS_PRICE_PER_GB_MONTH = {
    "gp2": 0.10,
    "gp3": 0.08,
    "io1": 0.125,
    "io2": 0.125,
    "st1": 0.045,
    "sc1": 0.015,
    "standard": 0.05,
}

# Default price used when volume type is unknown
EBS_DEFAULT_PRICE_PER_GB = 0.10

# Elastic IP pricing
# AWS charges per hour for EIPs not associated with a running instance
# \$0.005 per hour * 730 hours per month = ~\$3.65 per month
EIP_MONTHLY_COST = 3.65


def estimate_ebs_monthly_cost(volume_type: str, size_gb: int) -> float:
    """
    Estimates monthly cost of an unattached EBS volume.

    Args:
        volume_type: EBS volume type string e.g. 'gp3', 'io1'.
        size_gb: Volume size in gigabytes.

    Returns:
        Estimated monthly cost in USD, rounded to 2 decimal places.
    """
    price_per_gb = EBS_PRICE_PER_GB_MONTH.get(
        volume_type.lower(),
        EBS_DEFAULT_PRICE_PER_GB
    )
    return round(price_per_gb * size_gb, 2)


def estimate_eip_monthly_cost() -> float:
    """
    Returns the standard monthly cost for an unused Elastic IP.

    Returns:
        Estimated monthly cost in USD.
    """
    return EIP_MONTHLY_COST