"""Serve the whiteboard. Run: python3 main.py [port], then open http://localhost:8000"""
import functools
import http.client
import http.server
import pathlib
import base64
import binascii
import json
import sys
import ideas

ROOT = pathlib.Path(__file__).parent
ERROR_STATUS = {"not_set_up": 503, "rejected": 502, "busy": 429, "unreachable": 504, "ai_error": 502}


def make_server(port=8000):
    class Handler(http.server.SimpleHTTPRequestHandler):
        def _json(self, status, value):
            body = json.dumps(value).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/api/services":
                self._json(200, {"services": ideas.services()})
                return
            return super().do_GET()

        def do_POST(self):
            if self.path != "/api/idea":
                self.send_error(404)
                return
            raw_length = self.headers.get("Content-Length")
            try:
                if raw_length is None:
                    raise ValueError
                length = int(raw_length)
            except ValueError:
                self._json(400, {"error": "bad_request", "message": "The request body is invalid."})
                return
            if length < 0:
                self._json(400, {"error": "bad_request", "message": "The request body is invalid."})
                return
            if length > 8 * 1024 * 1024:
                if length <= 64 * 1024 * 1024:
                    remaining = length
                    while remaining:
                        chunk = self.rfile.read(min(65536, remaining))
                        if not chunk:
                            break
                        remaining -= len(chunk)
                else:
                    self.close_connection = True
                self._json(413, {"error": "too_big", "message": "The drawing is too big to send."})
                return
            try:
                body = json.loads(self.rfile.read(length))
                if not isinstance(body, dict):
                    raise ValueError
                service, mode, image = body.get("service"), body.get("mode"), body.get("image")
                if service not in ideas.SERVICE_IDS or mode not in ideas.MODES or not isinstance(image, str):
                    raise ValueError
                png = base64.b64decode(image, validate=True)
                if not png.startswith(b"\x89PNG\r\n\x1a\n"):
                    raise ValueError
            except (ValueError, TypeError, binascii.Error, json.JSONDecodeError):
                self._json(400, {"error": "bad_request", "message": "The request is invalid."})
                return
            try:
                answer = ideas.ask(service, mode, png)
            except ideas.IdeaError as exc:
                status = ERROR_STATUS[exc.kind]
                self._json(status, {"error": exc.kind, "message": exc.message})
                return
            self._json(200, {"service": service, "title": answer["title"], "saw": answer["saw"], "idea": answer["idea"]})

    handler = functools.partial(Handler, directory=str(ROOT))
    return http.server.ThreadingHTTPServer(("", port), handler)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"Whiteboard running at http://localhost:{port}")
    make_server(port).serve_forever()
