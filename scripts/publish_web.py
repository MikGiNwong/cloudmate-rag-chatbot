"""Build and manually publish the React web app to Amplify with --apply."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import ssl
import subprocess
import sys
import time
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
import zipfile

from botocore.exceptions import BotoCoreError, ClientError
import certifi

from aws_common import CONFIG, safe_error, session_and_outputs

ROOT = Path(__file__).resolve().parents[1]


def publish(profile: str, stack: str) -> dict:
    session, outputs = session_and_outputs(profile, stack)
    api = urlsplit(outputs["ApiBaseUrl"])
    if api.scheme != "https" or not api.hostname.endswith(".execute-api.ap-northeast-2.amazonaws.com"):
        raise ValueError("Unexpected API output")
    node_bin = ROOT / ".tools/node/bin"
    npm = node_bin / "npm"
    command = str(npm) if npm.exists() else "npm"
    subprocess.run([command, "run", "build"], cwd=ROOT / "frontend", check=True,
                   env={**os.environ, "PATH": str(node_bin) + os.pathsep + os.environ.get("PATH", ""),
                        "VITE_API_BASE_URL": outputs["ApiBaseUrl"]})
    bundle = ROOT / ".tools/deploy/cloudmate-web.zip"
    bundle.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(bundle, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted((ROOT / "frontend/dist").rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(ROOT / "frontend/dist"))
    payload = bundle.read_bytes()
    amplify = session.client("amplify", config=CONFIG)
    deployment = amplify.create_deployment(appId=outputs["WebAppId"], branchName="main")
    upload_url = deployment["zipUploadUrl"]
    if urlsplit(upload_url).scheme != "https":
        raise ValueError("Expected HTTPS deployment upload")
    # The signed upload URL is never printed, saved in evidence, or committed.
    request = Request(upload_url, data=payload, method="PUT", headers={"Content-Type": "application/zip"})
    with urlopen(request, timeout=90, context=ssl.create_default_context(cafile=certifi.where())) as upload:
        if upload.status not in {200, 201}:
            raise ValueError("Web bundle upload failed")
    job_id = deployment["jobId"]
    amplify.start_deployment(appId=outputs["WebAppId"], branchName="main", jobId=job_id)
    for _ in range(120):
        summary = amplify.get_job(appId=outputs["WebAppId"], branchName="main", jobId=job_id)["job"]["summary"]
        if summary["status"] == "SUCCEED":
            return {"status": "SUCCEED", "website_url": outputs["WebsiteUrl"],
                    "bundle_sha256": hashlib.sha256(payload).hexdigest()}
        if summary["status"] in {"FAILED", "CANCELLED"}:
            raise ValueError("Amplify deployment failed; inspect the job before retrying")
        time.sleep(5)
    raise TimeoutError("Deployment is still running; inspect before retrying")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", default="cloudmate")
    parser.add_argument("--stack", default="cloudmate")
    parser.add_argument("--apply", action="store_true", help="Upload and publish the web bundle")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not args.apply:
        print("Dry run: manual Amplify web deployment; no AWS calls. Use --apply only after approval.")
        return 0
    try:
        result = publish(args.profile, args.stack)
    except (BotoCoreError, ClientError, OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        print(safe_error(exc), file=sys.stderr)
        return 1
    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    print(rendered, end="")
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
