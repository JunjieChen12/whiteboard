"""Serve the whiteboard. Run: python3 main.py [port], then open http://localhost:8000"""
import functools
import http.server
import pathlib
import sys

ROOT = pathlib.Path(__file__).parent


def make_server(port=8000):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    return http.server.ThreadingHTTPServer(("", port), handler)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"Whiteboard running at http://localhost:{port}")
    make_server(port).serve_forever()
