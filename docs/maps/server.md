# Server map

Checked against commit `7772ac59a8e95db61318e0556cb2ad40663586f3` (`origin/main`). Covers `main.py` and `test_main.py`.

## Flow

Running `python3 main.py [port]` selects the supplied port or 8000, prints a local URL, then serves the directory containing `main.py` with `ThreadingHTTPServer` and `SimpleHTTPRequestHandler` (`main.py:1`, `main.py:7-18`). The empty host string binds on all interfaces (`main.py:10-12`). The handler is the standard static-file handler; there is no custom POST route or AI call. `test_main.py` starts the same server on an ephemeral port and verifies that `GET /` includes the board canvas (`test_main.py:8-18`).

```text
browser GET -> static file handler -> files beside main.py
browser POST -> no application endpoint currently defined
```

For this idea, the server boundary is where a POST endpoint would receive the board image, read the server-side API key, call the selected image-capable model, and return text. Those steps are proposed work, not existing behavior. On the machine checked for this map, `python3 --version` reported Python 3.14.4; `python3 -m pip list` showed `requests` 2.32.5 and no Anthropic package, and `importlib.util.find_spec` confirmed `requests` installed and `anthropic` absent. No `requirements*.txt`, `pyproject.toml`, or `Pipfile` exists at the repository root (checked with `find . -maxdepth 2`).

## Not checked

- The target Ubuntu server's Python version or installed packages; the environment values above are from the mapper machine.
- Tailscale/LAN firewall and proxy behavior, API credentials, provider choice, request limits, and error handling for a future endpoint.
