import base64
import http.client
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
                self.assertEqual(request.get_header("Content-type"), "application/json")
                if service == "claude":
                    self.assertEqual(request.get_header("X-api-key"), "test-key-123")
                    self.assertEqual(request.get_header("Anthropic-version"), "2026-10-21")
                    self.assertEqual(body["model"], "custom-claude")
                    self.assertEqual(body["messages"][0]["role"], "user")
                    parts = body["messages"][0]["content"]
                    self.assertEqual([part["type"] for part in parts], ["image", "text"])
                    self.assertEqual(parts[0]["source"]["media_type"], "image/png")
                    self.assertEqual(parts[0]["source"]["data"], base64.b64encode(self.PNG).decode())
                    instruction = parts[1]["text"]
                elif service == "openai":
                    self.assertEqual(request.get_header("Authorization"), "Bearer test-key-123")
                    self.assertEqual(body["model"], "custom-openai")
                    self.assertEqual(body["input"][0]["role"], "user")
                    parts = body["input"][0]["content"]
                    self.assertEqual([part["type"] for part in parts], ["input_text", "input_image"])
                    self.assertEqual(parts[1]["image_url"], "data:image/png;base64," + base64.b64encode(self.PNG).decode())
                    instruction = parts[0]["text"]
                else:
                    self.assertEqual(request.get_header("X-goog-api-key"), "test-key-123")
                    self.assertEqual(request.full_url, expected_urls[service])
                    self.assertEqual(len(body["contents"]), 1)
                    parts = body["contents"][0]["parts"]
                    self.assertEqual(parts[0]["inline_data"]["data"], base64.b64encode(self.PNG).decode())
                    instruction = parts[1]["text"]
                self.assertIn("How it could work", instruction)
                self.assertIn('"title"', instruction)
                if service == "claude": self.assertEqual(body["max_tokens"], 1024)
                elif service == "openai": self.assertEqual(body["max_output_tokens"], 1024)
                else:
                    self.assertEqual(body["generationConfig"]["maxOutputTokens"], 1024)
                    self.assertEqual(parts[0]["inline_data"]["mime_type"], "image/png")
                self.assertEqual(ideas._instruction("product"), instruction)

    def test_default_models_and_blank_override(self):
        for service, expected in [("claude", "claude-sonnet-5-6"), ("openai", "gpt-6-luna"), ("gemini", "gemini-helium")]:
            with self.subTest(service=service):
                env_key = ideas.SERVICES[service]["key"]
                override = ideas.SERVICES[service]["model_env"]
                _, (request, _) = self.call_fake(service, self.response_for(service, self.RAW), {env_key: "test-key-123", override: "  "})
                body = json.loads(request.data)
                model = body.get("model") or request.full_url.split("/models/")[1].split(":")[0]
                self.assertEqual(model, expected)

    def test_modes_have_specific_instruction_text(self):
        expected = {
            "product": 'This is a picture of a hand-drawn whiteboard sketch. Reply with only a JSON object with three string fields: "title" (a short title, under 10 words), "saw" (one or two sentences on what you see in the drawing) and "idea" (a product idea it suggests: what it is, who it\'s for, then the line \'How it could work:\' and a short list; under 200 words). In "idea", use short paragraphs, lines starting with "- " for lists, and a short line ending in ":" before a list as its subheading; no tables or markdown. If the drawing is unclear, say what you can make out in "saw" and give your best guess.',
            "story": 'This is a picture of a hand-drawn whiteboard sketch. Reply with only a JSON object with three string fields: "title" (a short title, under 10 words), "saw" (one or two sentences on what you see in the drawing) and "idea" (a short story or scene inspired by it; under 250 words). In "idea", use short paragraphs, lines starting with "- " for lists, and a short line ending in ":" before a list as its subheading; no tables or markdown. If the drawing is unclear, say what you can make out in "saw" and give your best guess.',
            "plan": 'This is a picture of a hand-drawn whiteboard sketch. Reply with only a JSON object with three string fields: "title" (a short title, under 10 words), "saw" (one or two sentences on what you see in the drawing) and "idea" (a step-by-step plan it describes, as a list). In "idea", use short paragraphs, lines starting with "- " for lists, and a short line ending in ":" before a list as its subheading; no tables or markdown. If the drawing is unclear, say what you can make out in "saw" and give your best guess.',
            "explain": 'This is a picture of a hand-drawn whiteboard sketch. Reply with only a JSON object with three string fields: "title" (a short title, under 10 words), "saw" (one or two sentences on what you see in the drawing) and "idea" (a clear explanation of the diagram or chart: its parts and what it means). In "idea", use short paragraphs, lines starting with "- " for lists, and a short line ending in ":" before a list as its subheading; no tables or markdown. If the drawing is unclear, say what you can make out in "saw" and give your best guess.',
        }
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
                self.assertEqual(seen[0], expected[mode])

    def test_answer_formats_and_provider_extraction(self):
        cases = [(self.RAW, {"title": "Title", "saw": "Seen", "idea": "Idea"}),
                 ("```json\n" + self.RAW + "\n```", {"title": "Title", "saw": "Seen", "idea": "Idea"}),
                 ("ordinary response", {"title": "", "saw": "", "idea": "ordinary response"})]
        for raw, expected in cases:
            for service in ideas.SERVICE_IDS:
                with self.subTest(service=service, raw=raw):
                    answer, _ = self.call_fake(service, self.response_for(service, raw), {ideas.SERVICES[service]["key"]: "test-key-123"})
                    self.assertEqual(answer, expected)

    def test_openai_top_level_output_text(self):
        answer, _ = self.call_fake("openai", {"output_text": self.RAW}, {"OPENAI_API_KEY": "test-key-123"})
        self.assertEqual(answer, {"title": "Title", "saw": "Seen", "idea": "Idea"})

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
                self.assertEqual(caught.exception.message, "Claude can't be reached right now. Check the server connection and try again.")
                self.assertNotIn("test-key-123", caught.exception.message)
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key-123"}), patch.object(ideas, "urlopen", side_effect=http.client.IncompleteRead(b"partial")):
            with self.assertRaises(ideas.IdeaError) as caught: ideas.ask("claude", "product", self.PNG)
        self.assertEqual(caught.exception.kind, "unreachable")

    def test_http_error_body_transport_failure_is_unreachable(self):
        class BrokenBody:
            def read(self): raise http.client.IncompleteRead(b"partial")
            def close(self): pass
        error = urllib.error.HTTPError("https://example.test", 429, "busy", {}, BrokenBody())
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key-123"}), patch.object(ideas, "urlopen", side_effect=error):
            with self.assertRaises(ideas.IdeaError) as caught: ideas.ask("claude", "product", self.PNG)
        self.assertEqual(caught.exception.kind, "unreachable")
        self.assertEqual(caught.exception.message, "Claude can't be reached right now. Check the server connection and try again.")

    def test_exact_provider_error_messages(self):
        expected = {401: "The Claude key on the server was not accepted.",
                    429: "Claude is busy or the account hit its limit. Try again in a minute.",
                    500: "Claude couldn't answer: upstream detail"}
        for status, message in expected.items():
            def fail(request, timeout): raise urllib.error.HTTPError(request.full_url, status, "failed", {}, __import__("io").BytesIO(b'{"error":{"message":"upstream detail"}}'))
            with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key-123"}), patch.object(ideas, "urlopen", side_effect=fail):
                with self.assertRaises(ideas.IdeaError) as caught: ideas.ask("claude", "product", self.PNG)
            self.assertEqual(caught.exception.message, message)

    def test_malformed_successes_are_ai_errors(self):
        samples = [b'{"candidates":[]}', b'{"content":null}', b"<html>not json</html>"]
        for service in ideas.SERVICE_IDS:
            for body in samples:
                with self.subTest(service=service, body=body), patch.dict(os.environ, {ideas.SERVICES[service]["key"]: "test-key-123"}), patch.object(ideas, "urlopen", return_value=FakeResponse(body)):
                    with self.assertRaises(ideas.IdeaError) as caught: ideas.ask(service, "product", self.PNG)
                    self.assertEqual(caught.exception.kind, "ai_error")
                    self.assertEqual(caught.exception.message, ideas.SERVICES[service]["name"] + " couldn't answer: " + body.decode()[:200])

    def test_surrounding_key_spaces_are_stripped_before_request(self):
        seen = []
        def fake(request, timeout):
            seen.append(request)
            return FakeResponse(self.response_for("claude", self.RAW))
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": " test-key-123 "}), patch.object(ideas, "urlopen", side_effect=fake):
            ideas.ask("claude", "product", self.PNG)
        self.assertEqual(seen[0].get_header("X-api-key"), "test-key-123")

    def test_invalid_key_rejected_before_network_and_echo_redacted(self):
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "bad\nsecret"}), patch.object(ideas, "urlopen") as opener:
            with self.assertRaises(ideas.IdeaError) as caught: ideas.ask("claude", "product", self.PNG)
        self.assertEqual(caught.exception.kind, "rejected")
        self.assertEqual(caught.exception.message, "The Claude key on the server was not accepted.")
        opener.assert_not_called()
        body = b'{"error":{"message":"bad-secret echoed"}}'
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "bad-secret"}), patch.object(ideas, "urlopen", side_effect=lambda req, timeout: (_ for _ in ()).throw(urllib.error.HTTPError(req.full_url, 500, "failed", {}, __import__("io").BytesIO(body)))):
            with self.assertRaises(ideas.IdeaError) as caught: ideas.ask("claude", "product", self.PNG)
        self.assertEqual(caught.exception.message, "Claude couldn't answer: [key] echoed")

    def test_empty_answer_is_ai_error(self):
        for service in ideas.SERVICE_IDS:
            with self.subTest(service=service):
                with self.assertRaises(ideas.IdeaError) as caught:
                    self.call_fake(service, self.response_for(service, "  "), {ideas.SERVICES[service]["key"]: "test-key-123"})
                self.assertEqual(caught.exception.kind, "ai_error")
                expected_body = json.dumps(self.response_for(service, "  "))
                self.assertEqual(caught.exception.message, ideas.SERVICES[service]["name"] + " couldn't answer: " + expected_body)

    def test_provider_parts_join(self):
        samples = {
            "claude": {"content": [{"type": "text", "text": '{"title":"A",'}, {"type": "text", "text": '"saw":"B","idea":"C"}'}]},
            "openai": {"output": [{"content": [{"type": "output_text", "text": '{"title":"A",'}]}, {"content": [{"type": "output_text", "text": '"saw":"B","idea":"C"}'}]}]},
            "gemini": {"candidates": [{"content": {"parts": [{"text": '{"title":"A",'}, {"text": '"saw":"B","idea":"C"}'}]}}]},
        }
        for service, sample in samples.items():
            answer, _ = self.call_fake(service, sample, {ideas.SERVICES[service]["key"]: "test-key-123"})
            self.assertEqual(answer, {"title": "A", "saw": "B", "idea": "C"})


if __name__ == "__main__": unittest.main()
