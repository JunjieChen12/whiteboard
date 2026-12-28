---
slug: ai-ideas
status: ready-for-review   # planning | ready-for-review | approved | implementing | verifying | done
created: 2026-12-28
---

# Turn drawings into ideas with AI

**Idea:** `IDEA.md` — what this is for and why, in plain language. Read it first.

## Open Questions

None.

## Watch List

| # | Noticed | What needs looking into | Raised to user? | Outcome |
|---|---------|-------------------------|-----------------|---------|

## Decision Log

Append-only. A reversal is a new entry superseding the old, never an edit.

| # | Decision | Rationale | Source |
|---|----------|-----------|--------|
| 1 | Mode is two-part | User picked Two-part on the plan-depth card | user |
| 2 | The picture sent is the whole drawing (every stroke, framed with a margin, on white), not just what is on screen | On an infinite board the visible window is arbitrary; "what is on the board" means the drawing. Size is capped so large boards still send a readable image | defaulted |
| 3 | The AI key is read from an environment variable on the server and never sent to the browser | IDEA.md constraint; simplest way to keep it server-side | defaulted |
| 4 | The server calls the AI with Python's standard library, adding no new packages | Server has no AI SDK and no requirements file (MAP.md); one HTTPS request needs nothing more | defaulted |
| 5 | One idea per press; pressing again replaces the panel's content | Chatting back and forth is out of scope (IDEA.md Not doing) | defaulted |
| 6 | Support all three AI services: Claude (Anthropic), ChatGPT (OpenAI) and Gemini (Google). Each is available when its key is set on the server. In the page you pick one service, or "All three" (shown when more than one is set up), which asks every available service and shows their ideas one after another in the panel | User typed on the service card: "make it for all three platforms. so Users can choose or have all three" (card 297df44a) | user |
| 7 | Mockups agreed: the 18 files in the Spec's Mockups table, in that order (gallery version gv-5b595eff-bc09-4722-a3e0-398e85a97ea6, question bff0da7a-6acc-49be-bf26-daddd0705336, group ga-07c7a9c2-7f6c-4592-87e7-1d4b79afba22). The designer's later v3 pass was not part of the agreed set | User pressed Approve these on the mockup card | user |
| 8 | "All three" asks the services one after another in the order Claude, ChatGPT, Gemini, not at the same time | The agreed All three mockups show this ("Starts after ChatGPT finishes"); it also keeps one press from firing several paid calls at once | defaulted |
| 9 | MAP.md's Not checked items: the server's runtime is this machine (Python 3.14, `requests` present, no SDKs, MAP.md); keys are the user's setup step, covered by the not-set-up state; provider payload and image limits come from the research (a ≤1568 px PNG is far below Claude's 10 MB / 8000 px, Gemini's 20 MB request and OpenAI's limits); the panel's look and phone behaviour are settled by the agreed mockups | Each unchecked item is either resolved by evidence in this thread or is a user setup step the Spec handles | defaulted |

## Spec

Builds on the merged infinite board (`index.html`, `main.py`, `test_main.py`; see MAP.md).

### Owners

- AI services table, keys and models, the instruction for each kind of idea, building each service's request, reading its answer and turning its errors into plain messages: new `ideas.py`. Caller: `main.py`.
- HTTP routes `/api/services` and `/api/idea`, request checks and status codes: `main.py`. Caller: `index.html`.
- Making the board picture, the idea button, kind/service pickers and the panel: `index.html`. No saved state anywhere.

### Server: `ideas.py`

- Services, in this order: `claude` (name "Claude"), `openai` ("ChatGPT"), `gemini` ("Gemini").
- Keys come only from the environment: `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`. A service is ready when its variable is set and not blank. Models default to `claude-sonnet-5-6`, `gpt-6-luna`, `gemini-helium`, each overridable by `WHITEBOARD_CLAUDE_MODEL`, `WHITEBOARD_OPENAI_MODEL`, `WHITEBOARD_GEMINI_MODEL`. Read at call time, so restarting with new variables is enough.
- `services()` returns `[{"id","name","ready"}]`. Never a key.
- `ask(service, mode, png_bytes)` returns the answer text or raises `IdeaError(kind, message)`, `kind` one of `not_set_up`, `rejected`, `busy`, `unreachable`, `ai_error`. Uses only `urllib.request` with a 60 s timeout; no new packages.
- Requests (from the research in this thread, docs cited there):
  - Claude: `POST https://api.anthropic.com/v1/messages`, headers `x-api-key`, `anthropic-version: 2026-10-21`, `content-type: application/json`; body `{"model", "max_tokens": 1024, "messages":[{"role":"user","content":[{"type":"image","source":{"type":"base64","media_type":"image/png","data"}},{"type":"text","text": <instruction>}]}]}`; answer = text of the `content[]` items of type `text`, joined.
  - ChatGPT: `POST https://api.openai.com/v1/responses`, `Authorization: Bearer <key>`; body `{"model","max_output_tokens":1024,"input":[{"role":"user","content":[{"type":"input_text","text"},{"type":"input_image","image_url":"data:image/png;base64,<data>"}]}]}`; answer = `output_text` if present, else the `text` of every `output[].content[]` item of type `output_text`, joined.
  - Gemini: `POST https://generativelanguage.googleapis.com/v1beta/models/<model>:generateContent`, header `x-goog-api-key`; body `{"contents":[{"parts":[{"inline_data":{"mime_type":"image/png","data"}},{"text"}]}],"generationConfig":{"maxOutputTokens":1024}}`; answer = `text` of `candidates[0].content.parts[]`, joined.
- Errors: missing key → `not_set_up` without any network call. HTTP 401/403 → `rejected` ("The <name> key on the server was not accepted."). 429 → `busy` ("<name> is busy or the account hit its limit. Try again in a minute."). Timeout, DNS or connection failure → `unreachable` ("Couldn't reach <name>."). Any other HTTP error, or a 200 with no answer text → `ai_error` ("<name> couldn't answer: <provider's error message, cut to 200 characters>"). Keys never appear in any message or log line.
- Instruction per kind of idea (`mode`), each starting with the same frame: "This is a picture of a hand-drawn whiteboard sketch. First say in one or two sentences what you see. Then, under a heading, give" + :
  - `product`: "a product idea it suggests: what it is, who it's for, and how it works, in under 200 words."
  - `story`: "a short story or scene inspired by it, under 250 words."
  - `plan`: "a step-by-step plan or flowchart it describes, as a numbered list."
  - `explain`: "a clear explanation of the diagram or chart: its parts and what it means."
  - Shared ending: "If the drawing is unclear, say what you can make out and give your best guess. Use plain text with short headings, no tables."

### Server: `main.py` routes

- `GET /api/services` → 200 `{"services": services()}`.
- `POST /api/idea`, JSON `{"service","mode","image"}` where `image` is base64 PNG without a `data:` prefix.
  - Body over 8 MB → 413 `{"error":"too_big","message":"The drawing is too big to send."}`.
  - Not JSON, unknown service or mode, image missing, not base64, or not starting with the PNG signature → 400 `{"error":"bad_request","message":...}`.
  - Otherwise call `ideas.ask`: success → 200 `{"service","text"}`; `IdeaError` → `{"error": kind, "message"}` with status `not_set_up` 503, `rejected` 502, `busy` 429, `unreachable` 504, `ai_error` 502.
- Static files keep working as now.

### Page: `index.html`

Look and layout follow the agreed mockups (Mockups table below).
- On load, the page asks `/api/services`. The service picker offers each ready service and, when two or more are ready, an option to ask them all, labelled "All three" when three are ready and "Both" when two are. If none is ready, pressing the idea button shows the "not set up" error from the mockups, naming the three key variables.
- Default kind: Product idea. Default service: the first ready one. Choices last until the page reloads.
- The picture: every stroke, drawn onto a separate canvas at its board position — eraser strokes erase only drawn strokes there — then put onto white, framed by the strokes' bounding box (including half each stroke's size) plus a 32-unit margin, scaled so the long edge is at most 1568 px and never more than 2× board size. Sent as PNG. It does not depend on the current pan or zoom.
- Nothing drawn (no strokes, or only eraser strokes) → the "Draw something first" error, with no request.
- Pressing the button opens the panel in its thinking state and disables the button until every request finishes. One service: one result. "All three": one request per ready service, one after another in the order Claude, ChatGPT, Gemini; the panel shows one section per service, labelled with its name, each showing waiting ("next"), thinking, its result or its own error, as in the All three mockups. One failing does not stop the next.
- Answer text is shown as plain text with line breaks kept (set as text, never as HTML).
- Error messages come from the server's `message`; a failed fetch (server down) shows "Couldn't reach the whiteboard server."
- Pressing again replaces the panel content. Closing the panel leaves the board as it was. Drawing, pan, zoom and the existing tools keep working as now with the panel closed.

### Mockups

Agreed set (Decision 7), in order. The build matches these for layout, wording and states.

| # | File | Screen / state | Size |
|---|------|----------------|------|
| 1 | `docs/plans/ai-ideas/artifacts/mockup-desktop-closed-v2.html` | Desktop board — closed | 1280×800 |
| 2 | `docs/plans/ai-ideas/artifacts/mockup-desktop-picker-v2.html` | Desktop board — service and idea style picker | 1280×800 |
| 3 | `docs/plans/ai-ideas/artifacts/mockup-desktop-thinking-v2.html` | Desktop board — Claude thinking | 1280×800 |
| 4 | `docs/plans/ai-ideas/artifacts/mockup-desktop-result-v2.html` | Desktop board — Claude product idea result | 1280×800 |
| 5 | `docs/plans/ai-ideas/artifacts/mockup-desktop-error-key-v2.html` | Desktop board — no AI key error | 1280×800 |
| 6 | `docs/plans/ai-ideas/artifacts/mockup-desktop-error-network-v2.html` | Desktop board — AI unreachable error | 1280×800 |
| 7 | `docs/plans/ai-ideas/artifacts/mockup-desktop-error-empty-v2.html` | Desktop board — nothing drawn error | 1280×800 |
| 8 | `docs/plans/ai-ideas/artifacts/mockup-phone-closed-v2.html` | Phone board — closed | 390×844 |
| 9 | `docs/plans/ai-ideas/artifacts/mockup-phone-picker-v2.html` | Phone board — service and idea style picker | 390×844 |
| 10 | `docs/plans/ai-ideas/artifacts/mockup-phone-thinking-v2.html` | Phone board — Claude thinking | 390×844 |
| 11 | `docs/plans/ai-ideas/artifacts/mockup-phone-result-v2.html` | Phone board — Claude product idea result | 390×844 |
| 12 | `docs/plans/ai-ideas/artifacts/mockup-phone-error-key-v2.html` | Phone board — no AI key error | 390×844 |
| 13 | `docs/plans/ai-ideas/artifacts/mockup-phone-error-network-v2.html` | Phone board — AI unreachable error | 390×844 |
| 14 | `docs/plans/ai-ideas/artifacts/mockup-phone-error-empty-v2.html` | Phone board — nothing drawn error | 390×844 |
| 15 | `docs/plans/ai-ideas/artifacts/mockup-desktop-all-three-thinking-v2.html` | Desktop board — All three sequential progress | 1280×800 |
| 16 | `docs/plans/ai-ideas/artifacts/mockup-desktop-all-three-result-v2.html` | Desktop board — All three mixed results | 1280×800 |
| 17 | `docs/plans/ai-ideas/artifacts/mockup-phone-all-three-thinking-v2.html` | Phone board — All three sequential progress | 390×844 |
| 18 | `docs/plans/ai-ideas/artifacts/mockup-phone-all-three-result-v2.html` | Phone board — All three mixed results | 390×844 |

### Not doing (this round)

See IDEA.md Not doing, plus: no streaming of the answer, no cancel button, no retries.

### Validation

- `python3 -m unittest test_main test_ideas` passes.
- New `test_ideas.py` (urlopen replaced by a fake): for each service, the request URL, headers and body shape, including the key header and the image; answer extraction from a sample response; missing key raises `not_set_up` with no network call; 401, 429, other HTTP error, timeout and empty answer map to the right kind and message; no message contains the key; each mode's instruction contains its own text.
- `test_main.py` extended (server on port 0, `ideas.ask` replaced): `/api/services` lists three services with `ready` and no key-like field; `/api/idea` returns 400 for each bad input above, 413 over 8 MB, 503 `not_set_up` when no key is set, 200 with the text on success, and the right status for each `IdeaError` kind; `GET /` still serves the board.
- Browser (Playwright, Chromium, desktop 1280×800 and phone 390×844 touch), server started with `ideas.ask` and `ideas.services` replaced by fakes (e.g. `python3 -c` importing `main` and `ideas`): picker shows only ready services and "All three" rules; empty board shows "Draw something first" without a request; a drawing sends one PNG whose bounds cover all strokes regardless of pan/zoom; thinking → result; "All three" with one fake failing asks them in order and shows two results and one error; server stopped shows the server error; closed panel leaves drawing working; screens match the agreed mockups.

## Deferred

| # | Item | Why it can wait | Source | Notes for the follow-up |
|---|------|-----------------|--------|-------------------------|
| 1 | Stop other people on your network from running up your AI bill (for example a passcode for the idea button) | The board has no login and is used by you on your own network; the button only runs when pressed | planning | `/api/idea` is open to anyone who can reach the server; keys stay server-side |
| 2 | Retry automatically when a service is busy | A busy service shows a plain "try again in a minute" message | planning | `IdeaError` kind `busy` (HTTP 429) is the hook |
| 3 | Cancel button and streaming the answer as it is written | A result comes in seconds; the panel shows a thinking state | planning | Panel thinking state per mockups |

## Accepted Risks

| Risk | Why accepted | Round |
|------|--------------|-------|

## Review Rounds

### Round 1 — 2026-12-28

**Lanes:** intent lens (claude / claude-opus-5-5); mechanics lens (gpt); cross-family: yes.

**Input:** `ddbfe8d` (PLAN.md at that commit). **State:** reserved.

**Changed since Round 0:** n/a (initial whole-Spec review)

| Lane | Reported | Finding | Lead verdict | Resolution |
|------|----------|---------|--------------|------------|

## Implementation Tasks

| # | Objective | Ownership boundary | Lane | Session id | Validation | Status |
|---|-----------|--------------------|------|-----------|------------|--------|

## Log
