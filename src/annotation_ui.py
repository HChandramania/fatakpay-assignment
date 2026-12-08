"""Small loopback-only annotation UI. Never logs requests or transcript content."""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import secrets
import threading
import webbrowser
from typing import Protocol


class AnnotationSession(Protocol):
    def state(self) -> dict: ...
    def action(self, payload: dict) -> dict: ...


def make_server(session: AnnotationSession) -> tuple[HTTPServer, str]:
    token = secrets.token_urlsafe(32)
    base = f"/{token}/"
    html = Path(__file__).with_name("annotation_ui.html").read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args: object) -> None:
            pass

        def respond(self, status: int, body: bytes, content_type: str = "application/json") -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            self.end_headers()
            self.wfile.write(body)

        def trusted_host(self) -> bool:
            return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

        def do_GET(self) -> None:
            if not self.trusted_host():
                self.respond(403, b'{"error":"HOST_REJECTED"}')
            elif self.path == base:
                self.respond(200, html, "text/html; charset=utf-8")
            elif self.path == base + "api":
                self.respond(200, json.dumps(session.state(), ensure_ascii=False).encode())
            else:
                self.respond(404, b'{"error":"NOT_FOUND"}')

        def do_POST(self) -> None:
            expected_origin = f"http://127.0.0.1:{self.server.server_port}"
            if (not self.trusted_host() or self.headers.get("Origin") != expected_origin
                    or self.path != base + "api" or self.headers.get("Content-Type") != "application/json"):
                self.respond(403, b'{"error":"REQUEST_REJECTED"}')
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 32768:
                    raise ValueError
                payload = json.loads(self.rfile.read(size))
                if not isinstance(payload, dict):
                    raise ValueError
                if payload.get("action") == "close":
                    self.respond(200, b'{"closed":true}')
                    threading.Thread(target=self.server.shutdown, daemon=True).start()
                    return
                result = session.action(payload)
                self.respond(200, json.dumps(result, ensure_ascii=False).encode())
            except ValueError as exc:
                # Only predeclared uppercase error codes may reach the UI.
                message = str(exc)
                import re
                code = message if re.fullmatch(r"[A-Z_]+(?:,[A-Z_]+)*", message) else "INVALID_INPUT"
                self.respond(400, json.dumps({"error": code}).encode())
            except (KeyError, TypeError, OSError):
                self.respond(400, b'{"error":"INVALID_INPUT_OR_SAVE_FAILED"}')

    server = HTTPServer(("127.0.0.1", 0), Handler)
    return server, f"http://127.0.0.1:{server.server_port}{base}"


def serve(session: AnnotationSession, open_browser: bool = True) -> None:
    server, url = make_server(session)
    print("Private local annotation UI (no external assets or request logs):", url)
    print("Keep this browser private. Ctrl+C or Close session stops the utility.")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        print("Local annotation session closed.")
