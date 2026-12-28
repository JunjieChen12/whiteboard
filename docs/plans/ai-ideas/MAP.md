# Map: turn the board into an idea

Checked against commit `7772ac59a8e95db61318e0556cb2ad40663586f3` (`origin/main`). See [frontend map](../../maps/frontend.md) and [server map](../../maps/server.md).

## Flow

The browser already holds all strokes in board coordinates and paints them into a canvas through the current pan/zoom transform (`index.html:44-53`, `index.html:81-92`). A new toolbar action can capture that rendered board and POST the image plus one of four requested modes to `main.py`; the page has no export, request, or side-panel code yet (`index.html:30-39`, `index.html:184-196`). The Python server currently serves static files only, so it needs a POST handler to accept the image and mode, call an image-capable AI API using a key kept on the server, and return the generated idea (`main.py:10-18`). The existing test only checks the static GET route, so endpoint and request behavior would need coverage in `test_main.py` (`test_main.py:8-18`).

```text
canvas + selected mode -> POST main.py -> image-capable AI API -> idea text
         ^                                                   |
         +---------------- side panel <- response ------------+
```

The checked machine has Python 3.14.4, `requests` 2.32.5, and no Anthropic SDK; no requirements file or equivalent was found at the repository root. The documented launch is `python3 main.py [port]` (default 8000), and the server binds all interfaces, which matches LAN/Tailscale access if network policy permits it (`main.py:1`, `main.py:10-18`).

## Not checked

- The target Ubuntu server's runtime and packages, network reachability, or API-key configuration.
- AI provider choice, exact image encoding and payload limits, authentication/rate controls, and user-facing error behavior.
- Browser behavior and accessibility of the proposed side panel.
