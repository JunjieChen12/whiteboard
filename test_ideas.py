import base64
import json
import os
import socket
import unittest
import urllib.error
from unittest.mock import patch

import ideas


class FakeResponse:
    def __init__(self, value): self.body = value if isinstance(value, bytes) else json.dumps(value).encode()
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def read(self): return self.body


class IdeasTests(unittest.TestCase):
    PNG = b"\x89PNG\r\n\x1a\nbytes"
    RAW = '{"title":" Title ","saw":" Seen ","idea":" Idea "}'

    def response_for(self, service, text):
        if service == "claude": return {"content": [{"type": "text", "text": text}]}
        if service == "openai": return {"output": [{"content": [{"type": "output_text", "text": text}]}]}
        return {"candidates": [{"content": {"parts": [{"text": text}]}}]}

    def call_fake(self, service, response, env=None):
        seen = []
        def fake(request, timeout):
            seen.append((request, timeout))
            return FakeResponse(response)
        with patch.dict(os.environ, env or {}, clear=False), patch.object(ideas, "urlopen", side_effect=fake):
            answer = ideas.ask(service, "product", self.PNG)
        return answer, seen[0]

    def test_services_order_and_ready_environment(self):
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": " a ", "OPENAI_API_KEY": " ", "GEMINI_API_KEY": "g"}, clear=True):
            self.assertEqual(ideas.services(), [{"id": "claude", "name": "Claude", "ready": True},
                                                {"id": "openai", "name": "ChatGPT", "ready": False},
                                                {"id": "gemini", "name": "Gemini", "ready": True}])

    def test_requests_answers_and_model_overrides(self):
        expected_urls = {"claude": "https://api.anthropic.com/v1/messages", "openai": "https://api.openai.com/v1/responses",
                         "gemini": "https://generativelanguage.googleapis.com/v1beta/models/custom-gemini:generateContent"}
        keys = {"claude": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY", "gemini": "GEMINI_API_KEY"}
        env_names = {"claude": "WHITEBOARD_CLAUDE_MODEL", "openai": "WHITEBOARD_OPENAI_MODEL", "gemini": "WHITEBOARD_GEMINI_MODEL"}
        for service in ideas.SERVICE_IDS:
            with self.subTest(service=service):
                answer, (request, timeout) = self.call_fake(service, self.response_for(service, self.RAW),
                    {keys[service]: "test-key-123", env_names[service]: "custom-" + service})
                self.assertEqual(answer, {"title": "Title", "saw": "Seen", "idea": "Idea"})
                self.assertEqual(request.full_url, expected_urls[service])
                self.assertEqual(timeout, 60)
                body = json.loads(request.data)
                if service == "claude":
                    self.assertEqual(request.get_header("X-api-key"), "test-key-123")
                    self.assertEqual(request.get_header("Anthropic-version"), "2026-10-21")
                    self.assertEqual(body["model"], "custom-claude")
                    parts = body["messages"][0]["content"]
                    self.assertEqual(parts[0]["source"]["data"], base64.b64encode(self.PNG).decode())
                    instruction = parts[1]["text"]
                elif service == "openai":
                    self.assertEqual(request.get_header("Authorization"), "Bearer test-key-123")
                    self.assertEqual(body["model"], "custom-openai")
                    parts = body["input"][0]["content"]
                    self.assertEqual(parts[1]["image_url"], "data:image/png;base64," + base64.b64encode(self.PNG).decode())
                    instruction = parts[0]["text"]
                else:
                    self.assertEqual(request.get_header("X-goog-api-key"), "test-key-123")
                    self.assertEqual(request.full_url, expected_urls[service])
                    parts = body["contents"][0]["parts"]
                    self.assertEqual(parts[0]["inline_data"]["data"], base64.b64encode(self.PNG).decode())
                    instruction = parts[1]["text"]
                self.assertIn("How it could work", instruction)
                self.assertIn('"title"', instruction)

    def test_modes_have_specific_instruction_text(self):
        expected = {"product": "a product idea it suggests", "story": "a short story or scene", "plan": "a step-by-step plan", "explain": "a clear explanation"}
        for mode, phrase in expected.items():
            with self.subTest(mode=mode):
                seen = []
                class Response(FakeResponse):
                    def read(self): return json.dumps({"content": [{"type": "text", "text": "plain"}]}).encode()
                def fake(request, timeout):
                    seen.append(json.loads(request.data)["messages"][0]["content"][1]["text"])
                    return Response(None)
                with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key-123"}), patch.object(ideas, "urlopen", side_effect=fake):
                    ideas.ask("claude", mode, self.PNG)
                self.assertIn(phrase, seen[0])

    def test_answer_formats_and_provider_extraction(self):
        cases = [(self.RAW, {"title": "Title", "saw": "Seen", "idea": "Idea"}),
                 ("```json\n" + self.RAW + "\n```", {"title": "Title", "saw": "Seen", "idea": "Idea"}),
                 ("ordinary response", {"title": "", "saw": "", "idea": "ordinary response"})]
        for raw, expected in cases:
            for service in ideas.SERVICE_IDS:
                with self.subTest(service=service, raw=raw):
                    answer, _ = self.call_fake(service, self.response_for(service, raw), {ideas.SERVICES[service]["key"]: "test-key-123"})
                    self.assertEqual(answer, expected)

    def test_missing_key_never_calls_provider(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(ideas, "urlopen") as open_mock:
            with self.assertRaises(ideas.IdeaError) as caught:
                ideas.ask("claude", "product", self.PNG)
        self.assertEqual(caught.exception.kind, "not_set_up")
        self.assertEqual(caught.exception.message, "No AI key is set up on the server. Ask the person who runs this whiteboard to add one.")
        open_mock.assert_not_called()

    def test_http_and_network_errors(self):
        errors = [(401, "rejected"), (403, "rejected"), (429, "busy"), (500, "ai_error")]
        for status, kind in errors:
            with self.subTest(status=status):
                def fail(request, timeout): raise urllib.error.HTTPError(request.full_url, status, "failed", {}, __import__("io").BytesIO(b'{"error":{"message":"upstream detail"}}'))
                with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key-123"}), patch.object(ideas, "urlopen", side_effect=fail):
                    with self.assertRaises(ideas.IdeaError) as caught: ideas.ask("claude", "product", self.PNG)
                self.assertEqual(caught.exception.kind, kind)
                self.assertNotIn("test-key-123", caught.exception.message)
                if status == 500: self.assertIn("upstream detail", caught.exception.message)
        for raised in [TimeoutError("late"), urllib.error.URLError("dns"), OSError("connection")]:
            with self.subTest(error=raised.__class__.__name__), patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key-123"}), patch.object(ideas, "urlopen", side_effect=raised):
                with self.assertRaises(ideas.IdeaError) as caught: ideas.ask("claude", "product", self.PNG)
                self.assertEqual(caught.exception.kind, "unreachable")
                self.assertNotIn("test-key-123", caught.exception.message)

    def test_empty_answer_is_ai_error(self):
        for service in ideas.SERVICE_IDS:
            with self.subTest(service=service):
                with self.assertRaises(ideas.IdeaError) as caught:
                    self.call_fake(service, self.response_for(service, "  "), {ideas.SERVICES[service]["key"]: "test-key-123"})
                self.assertEqual(caught.exception.kind, "ai_error")


if __name__ == "__main__": unittest.main()
