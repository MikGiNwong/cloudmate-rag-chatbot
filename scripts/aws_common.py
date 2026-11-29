"""Shared safe configuration for explicitly requested deployment scripts."""

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

CONFIG = Config(connect_timeout=5, read_timeout=30,
                retries={"total_max_attempts": 3, "mode": "adaptive"})


def session_and_outputs(profile: str, stack_name: str) -> tuple:
    session = boto3.Session(profile_name=profile, region_name="ap-northeast-2")
    stack = session.client("cloudformation", config=CONFIG).describe_stacks(StackName=stack_name)["Stacks"][0]
    tags = {tag["Key"]: tag["Value"] for tag in stack.get("Tags", [])}
    if tags.get("Project") != "CloudMate":
        raise ValueError("Stack must have the Project=CloudMate tag")
    if stack["StackStatus"] not in {"CREATE_COMPLETE", "UPDATE_COMPLETE", "IMPORT_COMPLETE", "UPDATE_ROLLBACK_COMPLETE"}:
        raise ValueError("Stack is not ready")
    return session, {item["OutputKey"]: item["OutputValue"] for item in stack.get("Outputs", [])}


def safe_error(exc: Exception) -> str:
    if isinstance(exc, ClientError):
        return "AWS API request failed; check credentials, permissions and AWS console events"
    return f"Operation failed ({type(exc).__name__}); no credentials or upstream response were printed"
