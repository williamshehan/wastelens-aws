import boto3
from botocore.exceptions import BotoCoreError, ClientError, NoCredentialsError, PartialCredentialsError


def validate_aws_config(config):
    if config.demo_mode:
        return

    if not config.aws.region or not config.aws.region.strip():
        raise ValueError("AWS region is required in live mode.")

    if not config.aws.access_key_id or not config.aws.access_key_id.strip():
        raise ValueError("AWS access key ID is required in live mode.")

    if not config.aws.secret_access_key or not config.aws.secret_access_key.strip():
        raise ValueError("AWS secret access key is required in live mode.")


def create_aws_session(config):
    if config.demo_mode:
        return None

    validate_aws_config(config)

    return boto3.Session(
        aws_access_key_id=config.aws.access_key_id,
        aws_secret_access_key=config.aws.secret_access_key,
        region_name=config.aws.region,
    )


def create_aws_client(config, service_name):
    session = create_aws_session(config)

    if session is None:
        return None

    return session.client(service_name)


def validate_aws_session(config):
    if config.demo_mode:
        return

    session = create_aws_session(config)
    sts_client = session.client("sts")

    try:
        sts_client.get_caller_identity()
    except (NoCredentialsError, PartialCredentialsError):
        raise ValueError("AWS credentials are missing or incomplete.")
    except ClientError as exc:
        raise ValueError(f"AWS authentication failed: {exc}")
    except BotoCoreError as exc:
        raise ValueError(f"AWS session error: {exc}")