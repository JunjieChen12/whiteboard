"""Server-side AI providers for whiteboard ideas."""
import base64
import http.client
import json
import os
import urllib.error
import urllib.request

urlopen = urllib.request.urlopen

SERVICE_IDS = ("claude", "openai", "gemini")
ERROR_KINDS = ("not_set_up", "rejected", "busy", "unreachable", "ai_error")
MODES = {
    "product": "a product idea it suggests: what it is, who it's for, then the line 'How it could work:' and a short list; under 200 words",
    "story": "a short story or scene inspired by it; under 250 words",
    "plan": "a step-by-step plan it describes, as a list",
    "explain": "a clear explanation of the diagram or chart: its parts and what it means",
}
SERVICES = {
    "claude": {"name": "Claude", "key": "ANTHROPIC_API_KEY", "model": "claude-sonnet-5-6", "model_env": "WHITEBOARD_CLAUDE_MODEL"},
    "openai": {"name": "ChatGPT", "key": "OPENAI_API_KEY", "model": "gpt-6-luna", "model_env": "WHITEBOARD_OPENAI_MODEL"},
    "gemini": {"name": "Gemini", "key": "GEMINI_API_KEY", "model": "gemini-helium", "model_env": "WHITEBOARD_GEMINI_MODEL"},
}


class IdeaError(Exception):
    def __init__(self, kind, message):
        self.kind = kind
        self.message = message
        super().__init__(message)


def services():
    return [{"id": service_id, "name": SERVICES[service_id]["name"],
             "ready": bool(os.environ.get(SERVICES[service_id]["key"], "").strip())}
            for service_id in SERVICE_IDS]


def _instruction(mode):
    return ('This is a picture of a hand-drawn whiteboard sketch. Reply with only a JSON object with three string fields: '
            '"title" (a short title, under 10 words), "saw" (one or two sentences on what you see in the drawing) and '
            '"idea" (' + MODES[mode] + '). In "idea", use short paragraphs, lines starting with "- " for lists, and a short '
            'line ending in ":" before a list as its subheading; no tables or markdown. If the drawing is unclear, say what you can make out in "saw" and give your best guess.')


def _provider_error(body, key=""):
    raw = body.decode("utf-8", errors="replace")
    try:
        value = json.loads(raw)
        msg = value.get("error", {}).get("message") if isinstance(value, dict) and isinstance(value.get("error"), dict) else None
        if isinstance(msg, str) and msg:
            raw = msg
    except (ValueError, TypeError):
        pass
    if key:
        raw = raw.replace(key, "[key]")
    return raw[:200]


def _extract(service_id, value):
    if not isinstance(value, dict):
        return ""
    if service_id == "claude":
        content = value.get("content")
        if not isinstance(content, list):
            return ""
        return "".join(item["text"] for item in content if isinstance(item, dict) and item.get("type") == "text" and isinstance(item.get("text"), str))
    if service_id == "openai":
        if isinstance(value.get("output_text"), str):
            return value["output_text"]
        outputs = value.get("output")
        if not isinstance(outputs, list):
            return ""
        return "".join(item["text"] for output in outputs if isinstance(output, dict)
                       for content in [output.get("content")] if isinstance(content, list)
                       for item in content if isinstance(item, dict) and item.get("type") == "output_text" and isinstance(item.get("text"), str))
    candidates = value.get("candidates")
    if not isinstance(candidates, list) or not candidates or not isinstance(candidates[0], dict):
        return ""
    content = candidates[0].get("content")
    if not isinstance(content, dict) or not isinstance(content.get("parts"), list):
        return ""
    return "".join(item["text"] for item in content["parts"] if isinstance(item, dict) and isinstance(item.get("text"), str))


def _answer(raw):
    raw = raw.strip()
    candidate = raw
    if candidate.startswith("```"):
        lines = candidate.splitlines()
        if len(lines) >= 2 and lines[-1].strip() == "```" and lines[0].strip() in ("```", "```json"):
            candidate = "\n".join(lines[1:-1]).strip()
    try:
        value = json.loads(candidate)
    except (ValueError, TypeError):
        value = None
    if isinstance(value, dict) and all(isinstance(value.get(k), str) for k in ("title", "saw", "idea")):
        return {k: value[k].strip() for k in ("title", "saw", "idea")}
    return {"title": "", "saw": "", "idea": raw}


def ask(service, mode, png_bytes):
    config = SERVICES[service]
    name = config["name"]
    key = os.environ.get(config["key"], "").strip()
    if not key:
        raise IdeaError("not_set_up", "No AI key is set up on the server. Ask the person who runs this whiteboard to add one.")
    model = os.environ.get(config["model_env"], "").strip() or config["model"]
    if any((ord(char) < 32 and char != "\t") or ord(char) == 127 or ord(char) > 255 for char in key):
        raise IdeaError("rejected", f"The {name} key on the server was not accepted.")
    data = base64.b64encode(png_bytes).decode("ascii")
    instruction = _instruction(mode)
    if service == "claude":
        url = "https://api.anthropic.com/v1/messages"
        headers = {"x-api-key": key, "anthropic-version": "2026-10-21", "content-type": "application/json"}
        payload = {"model": model, "max_tokens": 1024, "messages": [{"role": "user", "content": [
            {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": data}}, {"type": "text", "text": instruction}]}]}
    elif service == "openai":
        url = "https://api.openai.com/v1/responses"
        headers = {"Authorization": "Bearer " + key, "content-type": "application/json"}
        payload = {"model": model, "max_output_tokens": 1024, "input": [{"role": "user", "content": [
            {"type": "input_text", "text": instruction}, {"type": "input_image", "image_url": "data:image/png;base64," + data}]}]}
    else:
        url = "https://generativelanguage.googleapis.com/v1beta/models/" + model + ":generateContent"
        headers = {"x-goog-api-key": key, "content-type": "application/json"}
        payload = {"contents": [{"parts": [{"inline_data": {"mime_type": "image/png", "data": data}}, {"text": instruction}]}],
                   "generationConfig": {"maxOutputTokens": 1024}}
    request = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers, method="POST")

    def read_body(response):
        try:
            return response.read()
        except (urllib.error.URLError, TimeoutError, OSError, http.client.HTTPException):
            raise IdeaError("unreachable", f"{name} can't be reached right now. Check the server connection and try again.") from None

    try:
        with urlopen(request, timeout=60) as response:
            body = read_body(response)
    except urllib.error.HTTPError as exc:
        try:
            message = _provider_error(read_body(exc), key)
        finally:
            exc.close()
        if exc.code in (401, 403):
            raise IdeaError("rejected", f"The {name} key on the server was not accepted.")
        if exc.code == 429:
            raise IdeaError("busy", f"{name} is busy or the account hit its limit. Try again in a minute.")
        raise IdeaError("ai_error", f"{name} couldn't answer: {message}")
    except (urllib.error.URLError, TimeoutError, OSError, http.client.HTTPException):
        raise IdeaError("unreachable", f"{name} can't be reached right now. Check the server connection and try again.")
    try:
        value = json.loads(body.decode("utf-8"))
    except ValueError:
        raw = ""
    else:
        raw = _extract(service, value)
    if not raw.strip():
        message = _provider_error(body, key)
        raise IdeaError("ai_error", f"{name} couldn't answer: {message}")
    return _answer(raw)
