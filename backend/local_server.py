import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse

from app import CORS_HEADERS, lambda_handler

PORT = 3000


class GiftrixHandler(BaseHTTPRequestHandler):
    def _send_lambda_response(self, resp: dict):
        self.send_response(resp.get("statusCode", 200))
        headers = resp.get("headers") or CORS_HEADERS
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        body = resp.get("body", "")
        if body:
            self.wfile.write(body.encode("utf-8"))

    def do_OPTIONS(self):
        path = urlparse(self.path).path
        resp = lambda_handler({"httpMethod": "OPTIONS", "path": path}, None)
        self._send_lambda_response(resp)

    def do_GET(self):
        path = urlparse(self.path).path
        resp = lambda_handler({"httpMethod": "GET", "path": path, "body": ""}, None)
        self._send_lambda_response(resp)

    def do_POST(self):
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length") or 0)
        raw_body = self.rfile.read(length).decode("utf-8") if length else "{}"
        resp = lambda_handler({"httpMethod": "POST", "path": path, "body": raw_body}, None)
        self._send_lambda_response(resp)

    def log_message(self, format, *args):
        print(f"[Giftrix API] {format % args}")


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", PORT), GiftrixHandler)
    print(f"Giftrix local server listening on http://127.0.0.1:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")