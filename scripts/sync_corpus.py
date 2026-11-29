"""Upload the reviewed corpus and run chargeable embedding ingestion with --apply."""

import argparse
import base64
import hashlib
import json
from pathlib import Path
import sys
import time

from botocore.exceptions import BotoCoreError, ClientError

from aws_common import CONFIG, safe_error, session_and_outputs
from prepare_corpus import ROOT, prepare


def synchronize(profile: str, stack: str) -> dict:
    prepared = prepare()
    session, outputs = session_and_outputs(profile, stack)
    s3 = session.client("s3", config=CONFIG)
    prefix = outputs["DocumentsPrefix"]
    if prefix != "documents/knowledge/":
        raise ValueError("Unexpected data source prefix")
    verified = []
    for document in prepared["files"]:
        for name in (document["document"], document["document"] + ".metadata.json"):
            path = ROOT / "data/documents" / name
            digest = hashlib.sha256(path.read_bytes()).digest()
            key = prefix + name
            s3.upload_file(str(path), outputs["DocumentsBucketName"], key, ExtraArgs={
                "ContentType": "application/json" if name.endswith(".json") else "text/plain; charset=utf-8",
                "ServerSideEncryption": "AES256", "ChecksumAlgorithm": "SHA256",
            })
            head = s3.head_object(Bucket=outputs["DocumentsBucketName"], Key=key, ChecksumMode="ENABLED")
            if head.get("ChecksumSHA256") != base64.b64encode(digest).decode():
                raise ValueError("Uploaded file checksum mismatch")
            verified.append({"file": name, "sha256": digest.hex(), "verified": True})
    bedrock = session.client("bedrock-agent", config=CONFIG)
    identifiers = {"knowledgeBaseId": outputs["KnowledgeBaseId"], "dataSourceId": outputs["KnowledgeDataSourceId"]}
    job_id = bedrock.start_ingestion_job(**identifiers)["ingestionJob"]["ingestionJobId"]
    for _ in range(200):
        job = bedrock.get_ingestion_job(**identifiers, ingestionJobId=job_id)["ingestionJob"]
        if job["status"] == "COMPLETE":
            return {"status": "COMPLETE", "documents": prepared["documents"], "objects": verified,
                    "statistics": job.get("statistics", {})}
        if job["status"] in {"FAILED", "STOPPED"}:
            raise ValueError("Ingestion failed; inspect the job in the Bedrock console")
        time.sleep(6)
    raise TimeoutError("Ingestion is still running; inspect before retrying")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", default="cloudmate")
    parser.add_argument("--stack", default="cloudmate")
    parser.add_argument("--apply", action="store_true", help="Upload and incur embedding/storage charges")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not args.apply:
        print("Dry run: 8 reviewed documents and their metadata; no AWS calls. Use --apply only after approval.")
        return 0
    try:
        result = synchronize(args.profile, args.stack)
    except (BotoCoreError, ClientError, OSError, ValueError, KeyError) as exc:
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
