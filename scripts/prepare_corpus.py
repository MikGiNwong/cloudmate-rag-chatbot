"""Validate the public learning corpus and build metadata and runtime manifest."""

import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


def prepare() -> dict:
    manifest = json.loads((ROOT / "data/corpus_manifest.json").read_text(encoding="utf-8"))
    seen = set()
    files = []
    for document in manifest:
        doc_id = document["doc_id"]
        if not re.fullmatch(r"[a-z0-9-]+", doc_id) or doc_id in seen:
            raise ValueError("Invalid or duplicate document ID")
        seen.add(doc_id)
        source = urlsplit(document["source_url"])
        if source.scheme != "https" or source.hostname != "docs.aws.amazon.com" or source.query:
            raise ValueError("Only canonical AWS documentation URLs are allowed")
        path = ROOT / "data/documents" / f"{doc_id}.txt"
        text = path.read_text(encoding="utf-8")
        if not text.strip() or document["source_url"] not in text:
            raise ValueError("Document or source is missing")
        if re.search(r"\b\d{12}\b|AKIA[A-Z0-9]{16}|/Users/|-----BEGIN .*PRIVATE KEY", text):
            raise ValueError("Potential private information in corpus")
        metadata = {"metadataAttributes": {"doc_id": doc_id, "title": document["title"],
                                           "source_url": document["source_url"],
                                           "source_type": document["source_type"]}}
        path.with_suffix(".txt.metadata.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        files.append({"document": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    (ROOT / "backend/chat/corpus_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"documents": len(manifest), "files": files}


def main() -> int:
    print(json.dumps(prepare(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
