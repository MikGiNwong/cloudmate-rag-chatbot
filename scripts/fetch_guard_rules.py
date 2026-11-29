"""Download the pinned AWS guard rule data; does not install or run a tool."""

import base64
import hashlib
import json
from pathlib import Path
import ssl
from urllib.request import urlopen

import certifi

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    selection = json.loads((ROOT / "infrastructure/rules/aws_s3_selection.json").read_text())
    destination = ROOT / ".tools/cfn-guard/rules"
    destination.mkdir(parents=True, exist_ok=True)
    context = ssl.create_default_context(cafile=certifi.where())
    for rule in selection["rules"]:
        url = "https://api.github.com/repos/aws-cloudformation/aws-guard-rules-registry/git/blobs/" + rule["blob_sha"]
        with urlopen(url, context=context, timeout=30) as response:
            blob = json.load(response)
        content = base64.b64decode(blob["content"])
        if hashlib.sha256(content).hexdigest() != rule["sha256"]:
            raise ValueError("AWS rule checksum mismatch")
        (destination / Path(rule["path"]).name).write_bytes(content)
    print(f"Downloaded and verified {len(selection['rules'])} pinned AWS rules; no AWS account calls")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
