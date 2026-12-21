"""Loopback-only sandbox. No hardware connections and no filesystem API."""

import json
import mimetypes
import subprocess
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from sim import geometry, trial

ROOT = Path(__file__).parent / "dist"
config, mesh = geometry()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, data=b"", mime="text/plain"):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.end_headers()
        self.wfile.write(data)

    def serve_json(self, obj):
        self.reply(
            200,
            json.dumps(obj, allow_nan=False, separators=(",", ":")).encode(),
            "application/json",
        )

    def allowed(self):
        return self.headers.get("Host") in [
            f"{h}:{self.server.server_port}" for h in ("127.0.0.1", "localhost")
        ]

    def do_GET(self):
        if not self.allowed():
            return self.reply(403)
        if self.path == "/model":
            return self.serve_json(config)
        if self.path == "/mesh":
            return self.reply(200, mesh, "application/octet-stream")
        path = self.path.partition("?")[0]
        file = ROOT / ("index.html" if path == "/" else path[1:])
        if file.parent != ROOT or not file.is_file():
            return self.reply(404)
        self.reply(
            200,
            file.read_bytes(),
            mimetypes.guess_type(file)[0] or "application/octet-stream",
        )

    def do_POST(self):
        if (
            not self.allowed()
            or self.path != "/trial"
            or self.headers.get("Content-Type") != "application/json"
        ):
            return self.reply(403)
        try:
            n = int(self.headers.get("Content-Length", 0))
            if not 0 < n <= 2048:
                raise ValueError
            self.serve_json(trial(json.loads(self.rfile.read(n))))
        except (ValueError, TypeError, KeyError, OverflowError):
            self.reply(400)
        except subprocess.SubprocessError:
            self.reply(503)


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 8766), Handler) as server:
        server.timeout = 2
        if "--open" in sys.argv:
            webbrowser.open("http://127.0.0.1:8766")
        try:
            server.serve_forever(poll_interval=2)
        except KeyboardInterrupt:
            pass
