"""Verify real RAG HTTP responses; model and retrieval charges may apply."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def chat_url(value: str) -> str:
    parts = urlsplit(value)
    local = parts.hostname in {"localhost", "127.0.0.1", "::1"}
    if (not parts.hostname or parts.scheme not in {"http", "https"}
            or (parts.scheme == "http" and not local) or parts.username or parts.password
            or parts.query or parts.fragment):
        raise ValueError("Use an HTTPS URL without credentials or query parameters")
    path = parts.path.rstrip("/")
    if not path.endswith("/chat"):
        path += "/chat"
    return urlunsplit((parts.scheme, parts.netloc, path, "", ""))


def validate_answer(payload: dict, expected: dict) -> bool:
    if not isinstance(payload, dict) or payload.get("status") != expected["expected_status"]:
        return False
    answer, sources = payload.get("answer"), payload.get("sources")
    if not isinstance(answer, str) or not answer.strip() or not isinstance(sources, list):
        return False
    if re.search(r"\b\d{12}\b|arn:aws:|s3://|/Users/", json.dumps(payload)):
        return False
    if payload["status"] == "insufficient_evidence":
        return sources == []
    if not sources:
        return False
    for source in sources:
        if not isinstance(source, dict) or not isinstance(source.get("id"), int):
            return False
        url = urlsplit(source.get("url", ""))
        if (url.scheme != "https" or url.hostname != "docs.aws.amazon.com"
                or not isinstance(source.get("title"), str) or not source["title"]):
            return False
    citations = {int(value) for value in re.findall(r"\[(\d+)\]", answer)}
    source_ids = {source["id"] for source in sources}
    doc_ids = {source.get("doc_id") for source in sources}
    return (citations == source_ids and bool(doc_ids.intersection(expected["expected_sources"])))


def verify(url: str, case: dict) -> dict:
    started = time.monotonic()
    result = {"id": case["id"], "question": case["question"], "passed": False,
              "expected_status": case["expected_status"]}
    request = Request(url, data=json.dumps({"question": case["question"]}, ensure_ascii=False).encode(),
                      headers={"Content-Type": "application/json", "Accept": "application/json"}, method="POST")
    try:
        with urlopen(request, timeout=35) as response:
            result["http_status"] = response.status
            payload = json.loads(response.read(65536).decode("utf-8"))
            valid = validate_answer(payload, case)
            result["passed"] = response.status == 200 and response.headers.get_content_type() == "application/json" and valid
            if valid:
                result["response"] = payload
            else:
                result["error"] = "Unexpected or unsafe answer contract"
    except HTTPError as exc:
        result.update(http_status=exc.code, error="HTTP request failed")
    except (URLError, OSError, ValueError, TypeError) as exc:
        result["error"] = type(exc).__name__
    result["duration_seconds"] = round(time.monotonic() - started, 3)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Deployed API base URL or /chat URL")
    parser.add_argument("--cases", type=Path, default=ROOT / "data/evaluation_questions.json")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--interval", type=float, default=11, help="Pause between requests to respect chat throttling")
    args = parser.parse_args()
    if args.interval < 0:
        parser.error("--interval must not be negative")
    try:
        url = chat_url(args.url)
    except ValueError as exc:
        parser.error(str(exc))
    cases = json.loads(args.cases.read_text(encoding="utf-8"))
    results = []
    for index, case in enumerate(cases):
        if index:
            time.sleep(args.interval)
        result = verify(url, case)
        results.append(result)
        print(json.dumps(result, ensure_ascii=False), flush=True)
    report = {"checked_at_utc": datetime.now(timezone.utc).isoformat(), "url": url,
              "target": "local" if urlsplit(url).hostname in {"localhost", "127.0.0.1", "::1"} else "remote",
              "passed": all(result["passed"] for result in results), "results": results,
              "limitation": "Contract and expected source checks; factual correctness also requires manual review"}
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
