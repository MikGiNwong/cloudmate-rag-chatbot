"""Local HTTP adapter. POST /chat uses real AWS services and may incur charges."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import logging
from pathlib import Path
import sys
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.chat.app import lambda_handler as chat_handler
from backend.health.app import lambda_handler as health_handler


class Handler(BaseHTTPRequestHandler):
    def handle_request(self):
        path = urlsplit(self.path).path
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 <= size <= 6000:
                raise ValueError("Request body too large")
            body = self.rfile.read(size).decode("utf-8")
        except (ValueError, UnicodeError):
            self.send_error(400, "Invalid request body")
            return
        event = {"version": "2.0", "rawPath": path, "requestContext": {"http": {"method": self.command}},
                 "headers": dict(self.headers), "body": body, "isBase64Encoded": False}
        result = (health_handler if path == "/health" else chat_handler)(event, None)
        encoded = result["body"].encode("utf-8")
        self.send_response(result["statusCode"])
        for key, value in result["headers"].items():
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    do_GET = handle_request
    do_POST = handle_request
    do_PUT = handle_request
    do_DELETE = handle_request
    do_OPTIONS = handle_request

    def log_message(self, format, *args):
        # The default access log includes the full URL; omit it.
        return


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Use a valid local port")
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    print(f"Local API: http://127.0.0.1:{args.port}; /chat makes real AWS calls", flush=True)
    try:
        with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
            server.serve_forever()
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
