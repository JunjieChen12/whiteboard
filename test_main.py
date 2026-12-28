import base64
import json
import threading
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch

import ideas
from main import make_server


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server(0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def request(self, path, body=None):
        data = None if body is None else (body if isinstance(body, bytes) else json.dumps(body).encode())
        req = urllib.request.Request(self.base + path, data=data, method="GET" if data is None else "POST",
                                     headers={"Content-Type": "application/json"})
        try:
            response = urllib.request.urlopen(req)
        except urllib.error.HTTPError as exc:
            response = exc
        with response:
            return response.status, response.headers.get_content_type(), json.loads(response.read()) if path.startswith("/api/") else response.read().decode()

    def test_services_are_listed_without_keys(self):
        with patch.object(ideas, "services", return_value=[{"id": "claude", "name": "Claude", "ready": True},
                                                             {"id": "openai", "name": "ChatGPT", "ready": False},
                                                             {"id": "gemini", "name": "Gemini", "ready": False}]):
            status, content_type, result = self.request("/api/services")
        self.assertEqual((status, content_type), (200, "application/json"))
        self.assertEqual(len(result["services"]), 3)
        self.assertNotIn("key", json.dumps(result).lower())

    def test_bad_inputs(self):
        good = {"service": "claude", "mode": "product", "image": base64.b64encode(b"\x89PNG\r\n\x1a\ncontents").decode()}
        inputs = [b"not json", {}, {**good, "service": "unknown"}, {**good, "mode": "unknown"},
                  {"service": "claude", "mode": "product"}, {**good, "image": "%%%"},
                  {**good, "image": base64.b64encode(b"not png").decode()}]
        for body in inputs:
            with self.subTest(body=body):
                status, content_type, result = self.request("/api/idea", body)
                self.assertEqual((status, content_type, result["error"]), (400, "application/json", "bad_request"))

    def test_oversize_body_is_rejected_before_read(self):
        req = urllib.request.Request(self.base + "/api/idea", data=b"{}", method="POST",
                                     headers={"Content-Length": str(8 * 1024 * 1024 + 1), "Content-Type": "application/json"})
        with self.assertRaises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(req)
        with caught.exception as response:
            self.assertEqual(response.status, 413)
            self.assertEqual(json.loads(response.read()), {"error": "too_big", "message": "The drawing is too big to send."})

    def test_error_statuses_and_success(self):
        image = b"\x89PNG\r\n\x1a\ncontents"
        payload = {"service": "claude", "mode": "product", "image": base64.b64encode(image).decode()}
        for kind, expected in [("not_set_up", 503), ("rejected", 502), ("busy", 429), ("unreachable", 504), ("ai_error", 502)]:
            with self.subTest(kind=kind), patch.object(ideas, "ask", side_effect=ideas.IdeaError(kind, "provider said no")):
                status, _, result = self.request("/api/idea", payload)
                self.assertEqual((status, result), (expected, {"error": kind, "message": "provider said no"}))
        with patch.object(ideas, "ask", return_value={"title": "A title", "saw": "A drawing", "idea": "A result"}) as ask:
            status, _, result = self.request("/api/idea", payload)
            self.assertEqual((status, result), (200, {"service": "claude", "title": "A title", "saw": "A drawing", "idea": "A result"}))
            ask.assert_called_once_with("claude", "product", image)

    def test_provider_end_to_end(self):
        image = b"\x89PNG\r\n\x1a\nsubmitted"
        payload = {"service": "claude", "mode": "story", "image": base64.b64encode(image).decode()}
        class FakeResponse:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self): return json.dumps({"content": [{"type": "text", "text": '{"title":"T","saw":"S","idea":"I"}'}]}).encode()
        seen = []
        def fake_open(request, timeout):
            seen.append((request, timeout))
            return FakeResponse()
        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key-123"}), patch.object(ideas, "urlopen", side_effect=fake_open):
            status, _, result = self.request("/api/idea", payload)
        req, timeout = seen[0]
        sent = json.loads(req.data)
        encoded = sent["messages"][0]["content"][0]["source"]["data"]
        self.assertEqual((status, timeout, base64.b64decode(encoded)), (200, 60, image))
        self.assertIn("short story or scene", sent["messages"][0]["content"][1]["text"])
        self.assertEqual(result["idea"], "I")

    def test_root_still_serves_whiteboard(self):
        status, _, body = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn('<canvas id="board"', body)


if __name__ == "__main__":
    unittest.main()
