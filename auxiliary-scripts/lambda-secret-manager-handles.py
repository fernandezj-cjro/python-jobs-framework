import boto3
import json
import urllib.request
import urllib.error

secrets_client = boto3.client("secretsmanager")

def lambda_handler(event, context):
    secret_id = event["SecretId"]
    
    # 1. Custom On-Demand Health Check (Does NOT modify or rotate anything)
    if event.get("Action") == "testCurrent":
        current_secret = get_secret_dict(secret_id, "AWSCURRENT")
        validate_token_against_api(current_secret["token"])
        return {"status": "success", "message": "AWSCURRENT token is valid"}

    # 2. Standard AWS Secrets Manager 4-Step Rotation Lifecycle
    token = event["ClientRequestToken"]
    step = event["Step"]

    metadata = secrets_client.describe_secret(SecretId=secret_id)
    if not metadata.get("RotationEnabled"):
        raise ValueError(f"Secret {secret_id} does not have rotation enabled.")

    versions = metadata.get("VersionIdsToStages", {})
    if token not in versions:
        raise ValueError(f"Secret version {token} has no stage for rotation.")
    if "AWSCURRENT" in versions[token]:
        return  # Already current, nothing to do

    if step == "createSecret":
        create_secret(secret_id, token)
    elif step == "setSecret":
        set_secret(secret_id, token)
    elif step == "testSecret":
        test_secret(secret_id, token)
    elif step == "finishSecret":
        finish_secret(secret_id, token)
    else:
        raise ValueError(f"Invalid step parameter: {step}")


def create_secret(secret_id, token):
    """Step 1: Fetch a new token from your external API and save it as AWSPENDING."""
    # Ensure we don't overwrite an already-created pending version on retries
    try:
        secrets_client.get_secret_value(
            SecretId=secret_id, VersionId=token, VersionStage="AWSPENDING"
        )
        return
    except secrets_client.exceptions.ResourceNotFoundException:
        pass

    # Read static device credentials stored in the current secret
    current_secret = get_secret_dict(secret_id, "AWSCURRENT")
    
    # Call external API (replaces your bash curl) to get a fresh temporary token
    new_token = fetch_new_token_from_api(
        client_id=current_secret["client_id"],
        client_secret=current_secret["client_secret"]
    )
    
    # Preserve static credentials and update only the temporary token
    updated_secret = current_secret.copy()
    updated_secret["token"] = new_token

    secrets_client.put_secret_value(
        SecretId=secret_id,
        ClientRequestToken=token,
        SecretString=json.dumps(updated_secret),
        VersionStages=["AWSPENDING"]
    )


def set_secret(secret_id, token):
    """Step 2: Apply the new credential to the target service.
    (Not needed if the external API generated the token for us in Step 1.)
    """
    pass


def test_secret(secret_id, token):
    """Step 3: Verify the new AWSPENDING token works against the target API."""
    pending_secret = get_secret_dict(secret_id, "AWSPENDING", token)
    validate_token_against_api(pending_secret["token"])


def finish_secret(secret_id, token):
    """Step 4: Promote AWSPENDING to AWSCURRENT."""
    metadata = secrets_client.describe_secret(SecretId=secret_id)
    current_version = None

    for version_id, stages in metadata["VersionIdsToStages"].items():
        if "AWSCURRENT" in stages:
            if version_id == token:
                return  # Already promoted
            current_version = version_id
            break

    secrets_client.update_secret_version_stage(
        SecretId=secret_id,
        VersionStage="AWSCURRENT",
        MoveToVersionId=token,
        RemoveFromVersionId=current_version
    )


# --- Helper Functions (Replace with your actual API endpoints) ---

def get_secret_dict(secret_id, stage, token=None):
    kwargs = {"SecretId": secret_id, "VersionStage": stage}
    if token:
        kwargs["VersionId"] = token
    response = secrets_client.get_secret_value(**kwargs)
    return json.loads(response["SecretString"])

def fetch_new_token_from_api(client_id, client_secret):
    """Equivalent to your curl command requesting a new token."""
    url = "https://example.com"
    payload = json.dumps({"client_id": client_id, "client_secret": client_secret}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data["access_token"]

def validate_token_against_api(token):
    """Makes a lightweight read-only API call to prove the token works."""
    url = "https://example.com"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"}, method="GET")
    
    with urllib.request.urlopen(req, timeout=10) as resp:
        if resp.status != 200:
            raise RuntimeError(f"Token validation failed with HTTP {resp.status}")
