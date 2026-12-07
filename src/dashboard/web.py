"""Serveur HTTP du dashboard (bibliothèque standard uniquement)."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

INDEX_FILE = Path(__file__).resolve().parent / "static" / "index.html"
CSP = "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'"


def make_handler(state):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, code, body, content_type):
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", CSP)
            self.end_headers()
            self.wfile.write(body)

        def _json(self, obj, code=200):
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self._send(code, body, "application/json; charset=utf-8")

        def do_GET(self):
            url = urlparse(self.path)

            if url.path in ("/", "/index.html"):
                self._send(200, INDEX_FILE.read_bytes(), "text/html; charset=utf-8")
            elif url.path == "/api/state":
                self._json(state.snapshot())
            elif url.path == "/api/alerts":
                q = parse_qs(url.query)
                try:
                    limit = max(1, min(int(q.get("limit", ["100"])[0]), 500))
                except ValueError:
                    limit = 100
                self._json(state.alert_history(
                    limit=limit,
                    alert_type=q.get("type", [None])[0],
                    child_id=q.get("child", [None])[0]))
            else:
                self._json({"error": "not found"}, 404)

        def log_message(self, fmt, *args):
            pass  # pas de journal HTTP dans le terminal

    return Handler


def create_server(state, host, port):
    return ThreadingHTTPServer((host, port), make_handler(state))
