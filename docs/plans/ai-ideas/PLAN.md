---
slug: ai-ideas
status: verifying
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
| 10 | Each service is asked for a JSON answer `{title, saw, idea}`, parsed by `ideas.py`, and the panel shows the title, "What I saw" and "The idea" as in the result mockup; an answer that is not that JSON is shown whole as the idea. With several services, each section shows the same parts at full length (the All three mockup's one-line summaries were sample content) | Review round 1: the mockups show a structured result but the Spec returned one text block | review-round-1 |
| 11 | The toolbar button only opens the panel; only the picker's primary button sends; Close hides the panel and a run keeps going, reopened by the toolbar button | Review round 1: avoid paid requests before choosing, and losing results by closing | review-round-1 |
| 12 | The page limits each request to 90 s and the services lookup to 10 s; a failed lookup is retried on the next open or Try again | Review round 1: a dropped phone connection must not leave the panel stuck | review-round-1 |
| 13 | The page asks for the services on every picker open and every Try again; no cached "unknown" state (replaces that part of Decision 12) | Review round 2: a key added later must show up without reloading, which would lose the drawing | review-round-2 |
| 14 | Error screens also get "Try another style", and after a run with only errors the toolbar button opens the picker | Review round 2: otherwise a failed run strands the user, and reloading loses the drawing. A small addition to the agreed error mockups | review-round-2 |

## Spec

Builds on the merged infinite board (`index.html`, `main.py`, `test_main.py`; see MAP.md).

### Flow

```mermaid
flowchart LR
  T[Toolbar: Turn this into an idea] --> P[Picker: service + style]
  P -->|GET /api/services each open| S[main.py]
  P -->|Make a … idea: visible ink?| C{Ink?}
  C -->|no| E0[Nothing to send yet]
  C -->|yes, PNG of whole drawing| Q[One request per chosen service, in order]
  Q -->|POST /api/idea, 90 s limit| S
  S --> I[ideas.py ask]
  I -->|HTTPS, 60 s| A[Claude / ChatGPT / Gemini]
  A --> I -->|title, saw, idea or IdeaError| S --> R[Panel: result or error per service]
  R -->|Try another style| P
  R -->|Try again: fresh lookup, same chosen ids| Q
```

### Owners

- AI services table, keys and models, the instruction for each kind of idea, building each service's request, reading its answer and turning its errors into plain messages: new `ideas.py`. Caller: `main.py`.
- HTTP routes `/api/services` and `/api/idea`, request checks and status codes: `main.py`. Caller: `index.html`.
- Making the board picture, the idea button, kind/service pickers and the panel: `index.html`. No saved state anywhere.

### Server: `ideas.py`

- Services, in this order: `claude` (name "Claude"), `openai` ("ChatGPT"), `gemini` ("Gemini").
- Keys come only from the environment: `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`. A service is ready when its variable is set and not blank. Models default to `claude-sonnet-5-6`, `gpt-6-luna`, `gemini-helium`, each overridable by `WHITEBOARD_CLAUDE_MODEL`, `WHITEBOARD_OPENAI_MODEL`, `WHITEBOARD_GEMINI_MODEL`. Read at call time, so restarting with new variables is enough.
- `services()` returns `[{"id","name","ready"}]`. Never a key.
- `ask(service, mode, png_bytes)` returns `{"title", "saw", "idea"}` (see Answer format) or raises `IdeaError(kind, message)`, `kind` one of `not_set_up`, `rejected`, `busy`, `unreachable`, `ai_error`. Uses only `urllib.request` with a 60 s timeout; no new packages.
- Requests (from the research in this thread, docs cited there):
  - Claude: `POST https://api.anthropic.com/v1/messages`, headers `x-api-key`, `anthropic-version: 2026-10-21`, `content-type: application/json`; body `{"model", "max_tokens": 1024, "messages":[{"role":"user","content":[{"type":"image","source":{"type":"base64","media_type":"image/png","data"}},{"type":"text","text": <instruction>}]}]}`; raw answer = text of the `content[]` items of type `text`, joined.
  - ChatGPT: `POST https://api.openai.com/v1/responses`, `Authorization: Bearer <key>`; body `{"model","max_output_tokens":1024,"input":[{"role":"user","content":[{"type":"input_text","text"},{"type":"input_image","image_url":"data:image/png;base64,<data>"}]}]}`; raw answer = `output_text` if present, else the `text` of every `output[].content[]` item of type `output_text`, joined.
  - Gemini: `POST https://generativelanguage.googleapis.com/v1beta/models/<model>:generateContent`, header `x-goog-api-key`; body `{"contents":[{"parts":[{"inline_data":{"mime_type":"image/png","data"}},{"text"}]}],"generationConfig":{"maxOutputTokens":1024}}`; raw answer = `text` of `candidates[0].content.parts[]`, joined.
- Errors: missing key → `not_set_up` ("No AI key is set up on the server. Ask the person who runs this whiteboard to add one.", the agreed mockup wording) without any network call. HTTP 401/403 → `rejected` ("The <name> key on the server was not accepted."). 429 → `busy` ("<name> is busy or the account hit its limit. Try again in a minute."). Timeout, DNS or connection failure → `unreachable` ("<name> can't be reached right now. Check the server connection and try again."). Any other HTTP error, or a 200 with no answer text → `ai_error` ("<name> couldn't answer: <provider's error message, cut to 200 characters>"). Keys never appear in any message or log line.
- Instruction per kind of idea (`mode`): the frame "This is a picture of a hand-drawn whiteboard sketch. Reply with only a JSON object with three string fields: \"title\" (a short title, under 10 words), \"saw\" (one or two sentences on what you see in the drawing) and \"idea\" (" + the mode text + "). In \"idea\", use short paragraphs, lines starting with \"- \" for lists, and a short line ending in \":\" before a list as its subheading; no tables or markdown. If the drawing is unclear, say what you can make out in \"saw\" and give your best guess."
  - `product`: "a product idea it suggests: what it is, who it's for, then the line 'How it could work:' and a short list; under 200 words"
  - `story`: "a short story or scene inspired by it; under 250 words"
  - `plan`: "a step-by-step plan it describes, as a list"
  - `explain`: "a clear explanation of the diagram or chart: its parts and what it means"
- Answer format (owner: `ideas.py`): strip surrounding whitespace and an optional ```` ``` ```` / ```` ```json ```` fence from the raw answer, parse it as JSON; if it is an object whose `title`, `saw` and `idea` are strings, return them (trimmed). Otherwise return `{"title": "", "saw": "", "idea": <raw answer>}`, so the user still sees what the service said. An empty raw answer is `ai_error`.

### Server: `main.py` routes

- `GET /api/services` → 200 `{"services": services()}`.
- `POST /api/idea`, JSON `{"service","mode","image"}` where `image` is base64 PNG without a `data:` prefix.
  - Body over 8 MB → 413 `{"error":"too_big","message":"The drawing is too big to send."}`.
  - Not JSON, unknown service or mode, image missing, not base64, or not starting with the PNG signature → 400 `{"error":"bad_request","message":...}`.
  - Otherwise call `ideas.ask`: success → 200 `{"service","title","saw","idea"}`; `IdeaError` → `{"error": kind, "message"}` with status `not_set_up` 503, `rejected` 502, `busy` 429, `unreachable` 504, `ai_error` 502.
- Static files keep working as now.

### Page: `index.html`

Look, layout and wording follow the agreed mockups (Mockups table below); where the Spec quotes a message, it matches the mockup.
- Services: the page asks `/api/services` (10 s limit) every time it opens the picker and before every "Try again", and uses that answer. A failed or timed-out lookup counts as "server can't be reached". While the picker's lookup runs, its service row shows "Checking which AI services are available…".
- The toolbar's "✦ Turn this into an idea" button only opens the panel. It never sends a request:
  - while a run is in progress, or the last run produced at least one result, it reopens the panel on that run;
  - otherwise (no run yet, or the last run ended with only errors) it opens the picker ("What should this become?").
- The picker: the AI service choice offers each ready service and, when two or more are ready, an option to ask them all, labelled "All three" when three are ready and "Both" when two are. Below it, the four idea styles. Defaults: Product idea, and the first ready service. Choices last until the page reloads. Changing choices sends nothing.
- Only the picker's primary button ("Make a product idea →", wording following the chosen style) sends. Before sending:
  - Lookup failed → the "server can't be reached" error below. None ready → the not-set-up error (mockup wording).
  - The picture is made (next point). If it has no visible ink (no pixel with alpha above 128 of 255 before the white fill, e.g. everything was erased, leaving at most faint edges) → the "Nothing to send yet" error ("There's nothing on the board yet. Draw something first, then try again.", with "Back to drawing" returning to the picker). No request.
- The picture: every stroke, drawn onto a separate canvas at its board position — eraser strokes erase only drawn strokes there — framed by the strokes' bounding box (including half each stroke's size) plus a 32-unit margin, scaled so the long edge is at most 1568 px and never more than 2× board size, then put onto white and sent as PNG. It does not depend on the current pan or zoom.
- A run: one request per chosen service, one after another in the order Claude, ChatGPT, Gemini; the next starts when the previous ends, whatever its outcome. Each request has a 90 s limit in the page (the server's own call to the AI is limited to 60 s). One service: the panel shows thinking, then the result screen. Several: the panel shows one section per service, labelled with its name, each moving from "next" to thinking to its result or its own error, as in the All three mockups.
- Result: header "Your idea", badge "<service> · <style>", the title, "What I saw" with `saw`, and "The idea" with `idea`. In `idea`, lines starting with "- " show as list items; a line under 60 characters ending in ":" that is directly followed by a "- " line shows as a small subheading without the colon (like "How it could work" in the mockup); everything else as paragraphs. All text is set as text, never as HTML. If `title` or `saw` is empty, that part is left out and `idea` shows alone. With several services, the panel keeps the All three mockup's frame: header "All three results" ("Both results" for two), an intro line — while the run is going, "Working through the services in order. One result can finish or fail while the next continues."; once it ends, "Each service works independently. Here are the three outcomes for your drawing." ("two" for Both) — and one section per service with a status chip: "NEXT", "THINKING", "IDEA READY", "COULDN'T REACH AI" (kind `unreachable` or the page's server error) or "COULDN'T MAKE AN IDEA" (any other error). A ready section reads "IDEA READY" and shows the same parts as a single result, full length (the panel scrolls), even while later services are still running (the thinking mockup's "DONE" one-line summary was sample content); an error section shows the message, plus "The other results are still available." only when another section is ready.
- Errors show the server's `message` under "Couldn't make an idea", with "Try again" (after a fresh lookup, repeats the same request — exactly the service ids chosen before, the same style and a fresh picture; if no service was chosen yet, or a chosen one is no longer ready, it opens the refreshed picker instead of sending, so nothing unchosen is ever asked), "Try another style" (back to the picker, as below; added to the error screens so a failed service can be swapped) and Close. A failed fetch, or the 90 s limit, shows "The whiteboard server can't be reached right now. Check the server connection and try again."
- "Try another style" returns to the picker, keeping the current choices, and sends nothing.
- Close (× or Close) only hides the panel. A run in progress keeps going and its results are kept until a new run starts; the toolbar button brings them back. A new run replaces the previous results.
- While a run is in progress, the primary button is disabled. Drawing, pan, zoom and the existing tools keep working as now whether the panel is open or closed.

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
- New `test_ideas.py` (urlopen replaced by a fake): for each service, the request URL, headers and body shape, including the key header, the image and the mode's instruction; raw-answer extraction from a sample response; answer format: plain JSON, fenced JSON, and non-JSON text (falls back to `idea` = raw text); missing key raises `not_set_up` with no network call; 401, 429, other HTTP error, timeout and empty answer map to the right kind and message; no message contains the key.
- `test_main.py` extended, server on port 0:
  - with `ideas.ask` replaced: `/api/services` lists three services with `ready` and no key-like field; `/api/idea` returns 400 for each bad input above, 413 over 8 MB, the right status for each `IdeaError` kind, and 200 with `title`, `saw`, `idea` on success; `GET /` still serves the board;
  - one end-to-end request with only the provider call faked (replace `urlopen` as `ideas.py` uses it, not globally, so the test's own localhost request is real; Claude key set in the environment): the provider request carries the submitted PNG bytes (base64-decoded equal) and the chosen mode's instruction, and the fake provider's JSON answer comes back from `/api/idea` as `title`, `saw`, `idea`.
- Browser (Playwright, Chromium), server started with `ideas.services` and `ideas.ask` replaced by fakes (e.g. `python3 -c` importing `main` and `ideas`), at 1280×800: opening the picker, changing choices and closing sends no POST; picker offers only ready services and "All three"/"Both" by count; drawing a dot then erasing it fully and pressing send gives "Nothing to send yet" and no POST; a drawing sends one PNG whose bounds cover all strokes regardless of pan/zoom; single result shows title, What I saw, The idea; "All three" with one fake failing asks in order and shows two results and one error; closing during the first request and reopening after the last shows all three outcomes with no extra POST; a request that never answers shows the server error after 90 s (the limit may be shortened in the test) and the next service still runs; services lookup failing, then answering with none ready, then one ready, recovers through "Try again" without reloading (opening the picker, since nothing was chosen); with "Both" chosen and a third service becoming ready, "Try again" posts only to the two chosen; a pen tap fully erased by a same-size eraser tap at the same spot gives "Nothing to send yet"; an all-error "All three" run shows no "other results" line; a failed single run leads back to the picker through "Try another style" and through the toolbar button.
- Phone (390×844, touch), same fakes: open → picker → send → result, and the panel layout compared by eye with the phone mockups (screenshots in the verifier report).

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

**Input:** `ddbfe8d` (PLAN.md at that commit). **Outcome:** unclean (4 major upheld or downgraded; all fixed in the Spec).

**Changed since Round 0:** n/a (initial whole-Spec review)

| Lane | Reported | Finding | Lead verdict | Resolution |
|------|----------|---------|--------------|------------|
| intent | major | Result screen in the Spec (plain text) contradicts the agreed structured result mockups | upheld | Decision 10; Answer format and Result in Spec |
| intent | minor | One ambiguous "idea button"; Try again / Try another style unspecified | upheld | Page section names both buttons and both actions |
| intent | minor | Error wording disagrees with mockups; no `not_set_up` text | upheld | Mockup wording written into `ideas.py` errors and Page |
| intent | minor | Browser validation too heavy; "screens match" uncheckable | upheld | Behaviour once at 1280×800; phone only for the main path, compared by eye with screenshots |
| mechanics | major | Toolbar button may start a paid request before choosing | upheld | Decision 11; only the picker's primary button sends; test for zero POSTs |
| mechanics | major | Closing mid-run loses results or re-pays | upheld | Decision 11; Close hides, run continues, toolbar reopens it; test |
| mechanics | major | A dropped connection can hang a request forever | upheld | Decision 12; 90 s page limit per request, queue advances; test |
| mechanics | major | Fully erased board still sends a blank picture | downgraded to minor | Worst case is one wasted request that says the board is blank, not lost work. Fixed: visible-ink check before sending; test |
| mechanics | minor | No shared answer format for the structured result | upheld | Same fix as the intent major (Decision 10) |
| mechanics | minor | Route tests fake `ideas.ask`, so a bytes/base64 mix-up could pass | upheld | One end-to-end route test with only `urlopen` faked |
| mechanics | minor | Failed services lookup never recovers without reload | upheld | Decision 12; "unknown" state re-asked on open and Try again |

### Round 2 — 2026-12-28

**Lanes:** intent lens (claude); mechanics lens (other family); cross-family: yes.

**Input:** `554aeb9` (PLAN.md at that commit). **Outcome:** unclean (2 major upheld; all fixed in the Spec).

**Changed since Round 1:** diff `47069ef..554aeb9 -- docs/plans/ai-ideas/PLAN.md`. Decisions 10–12; `ideas.py`: `ask` returns `{title, saw, idea}`, new JSON instruction and Answer format, mockup wording for `not_set_up` and `unreachable`; `main.py`: 200 body is `{service, title, saw, idea}`; Page section rewritten (toolbar opens only, picker's primary button sends, visible-ink check, 90 s / 10 s page limits, unknown services retry, result layout, Try again / Try another style / Close behaviour); Validation rewritten (end-to-end route test, lighter browser checks).

| Lane | Reported | Finding | Lead verdict | Resolution |
|------|----------|---------|--------------|------------|
| intent | major | A failed single run strands the user: only Try again, and the toolbar reopens the error | upheld | Decision 14 |
| intent | minor | "Unknown" services state is extra machinery and misses keys added later | upheld | Decision 13 |
| intent | minor | "How it could work" subheading can't render under the no-headings instruction | upheld | Short line ending ":" renders as subheading; instruction updated |
| intent | minor | All three frame, intro and status chips not specified | upheld | Frame and chip mapping written into Page |
| mechanics | major | "None ready" stays cached after a key is added | upheld | Decision 13 (same fix as the intent minor) |
| mechanics | minor | Antialiased edges left by erasing pass an any-alpha check | upheld | Ink threshold alpha > 32 |
| mechanics | minor | End-to-end test could fake its own localhost request | upheld | Fake `urlopen` only as `ideas.py` uses it |
| mechanics | minor | Mockup wording used inconsistently ("Try another style", "What I saw") | declined | The strings quoted are identical in the Spec and the mockups; nothing to change |

### Round 3 — 2026-12-28

**Lanes:** intent lens (claude); mechanics lens (other family); cross-family: yes.

**Input:** `b933236` (PLAN.md at that commit). **Outcome:** clean (no blocking or major finding upheld; all minors fixed).

**Changed since Round 2:** diff `554aeb9..b933236 -- docs/plans/ai-ideas/PLAN.md`. Decisions 13–14; services asked on every picker open and Try again (no cached state); toolbar opens the picker after an all-error run; error screens get "Try another style"; ink threshold alpha > 32; `:` subheading rendering and instruction wording; All three frame and status chips; end-to-end test fakes `urlopen` only inside `ideas.py`; browser checks for those.

| Lane | Reported | Finding | Lead verdict | Resolution |
|------|----------|---------|--------------|------------|
| mechanics | major | "Try again" after a refreshed lookup could ask an unchosen service or nothing | downgraded to minor | Worst case is one extra paid request the user did press for; fixed: retries only the chosen ids, otherwise opens the picker; test |
| mechanics | minor | Alpha > 32 still passes the edges of a fully erased dot | upheld | Threshold alpha > 128; same-spot tap test |
| mechanics | minor | "The other results are still available" shown when there are none | upheld | Only when another section is ready; test |
| intent | minor | Two different intro lines in the agreed mockups | upheld | Running vs finished line, "two" for Both |
| intent | minor | "IDEA READY" vs the mockup's "DONE" summary | upheld | Full result with IDEA READY even mid-run; DONE was sample content |
| intent | minor | Try again after a failed lookup has nothing to send; no loading state | upheld | Opens the refreshed picker; "Checking which AI services are available…" |
| intent | minor | Any short line ending ":" (e.g. story dialogue) becomes a subheading | upheld | Only when the next line is a "- " item |

## Implementation Tasks

| # | Objective | Ownership boundary | Lane | Session id | Validation | Status |
|---|-----------|--------------------|------|-----------|------------|--------|
| T1 | Server: `ideas.py` (services, ask, IdeaError, three providers) and `main.py` routes `/api/services`, `/api/idea`, with `test_ideas.py` and extended `test_main.py` | `ideas.py`, `main.py`, `test_ideas.py`, `test_main.py`, `reports/T1.md` | standard, gpt-6-luna (attempt 2: brief sharpened; attempt 3: effort xhigh) | wc-f1d21398e6bb-worker-4 | `python3 -m unittest test_main test_ideas -v` | done |
| T2 | Page: idea button, picker, panel, whole-drawing PNG export and run logic in `index.html`, per the Spec and the 18 mockups; checked with a fake server and Playwright | `index.html`, `reports/T2.md`, scratch page-check harness | standard, gpt-6-luna (attempt 2: brief sharpened; attempt 3: effort xhigh); attempt 4: heavy, gpt-6.2-sol; attempt 5: heavy, effort xhigh | wc-f1d21398e6bb-worker-8 | Playwright check script (Browser + Phone bullets, regressions); `python3 -m unittest test_main` | done |

## Log

Build accepted: approval 01b52a04-c091-4278-ba3a-c3d8c1387a0b
- 2026-12-28 — Decomposed into T1 (server) and T2 (page), run in parallel with disjoint files; T2 tests against a fake HTTP server implementing the routes contract, and the sub-lead re-runs its browser check against the real `main.py` with `ideas` faked after both merge.
- 2026-12-28 — T1 attempt 1 sent back (band: bigger-scout): 200 replies without answer text returned as the idea, IncompleteRead uncaught, negative Content-Length hangs, 413 not received for real oversized bodies, key could reach logs via header ValueError, test gaps. Attempt 2 on a sharpened brief, same tier, same branch (wc-f1d21398e6bb-worker-3).
- 2026-12-28 — T1 attempt 2 sent back (band: bigger-scout): most fixes done, but a transport error while reading an HTTP error body still escapes ask, a broad except remains, report lacked a fresh run and some listed tests. Attempt 3: escalation rung effort xhigh (Standard tier), same branch (wc-f1d21398e6bb-worker-4).
- 2026-12-28 — Choice: T1, ideas.py key check: control characters below U+0020 (except tab), DEL and characters above U+00FF make the key `rejected` before any network call.
- 2026-12-28 — Choice: T1, ideas.py model override: a non-blank override is trimmed; whitespace-only selects the default.
- 2026-12-28 — Choice: T1, ideas.py 200 with no answer text: the raw body, cut to 200 characters (key redacted), is the provider message in `ai_error`.
- 2026-12-28 — Choice: T1, ideas.py fences: stripped only for a leading ``` or ```json with a closing standalone ```.
- 2026-12-28 — Choice: T1, main.py 400 wording: bad, missing or negative Content-Length → "The request body is invalid."; bad JSON or fields → "The request is invalid."
- 2026-12-28 — Choice: T1, main.py other POST paths return 404.
- 2026-12-28 — Choice: T1, main.py oversized body: after deciding 413 the body is read and discarded up to 64 MB so the client receives the 413; beyond that the connection is closed (worker did not list this; seen in attempt-2 review).
- 2026-12-28 — T1 accepted (band: bigger-scout): attempt 3 (Standard, effort xhigh), 23 tests pass on the merged branch. Its report kept only attempt 3 Cause lines; earlier causes are in commit messages e2c4d81..a76b96b.
- 2026-12-28 — T2 attempt 1 sent back (band: scout, plus my own screenshot comparison): drawing broken by strokes.forEach(drawStroke), header × dead, empty-board error screen wrong, Try again mid-run starts a concurrent run, keyboard cannot send, 90 s limit not covering the body, phone idea button covers Clear, picker/All three visual differences, packed unreadable code; check.mjs did not assert rendered strokes. Attempt 2 on a sharpened brief, same tier, same branch (wc-f1d21398e6bb-worker-5).
- 2026-12-28 — T2 attempt 2 hit its fails-twice guardrail on a phone-overlap check that compared the idea button with itself; work left uncommitted; the timeout check also leaked POSTs from earlier checks. Attempt 3: escalation rung effort xhigh (Standard tier), same worktree (wc-f1d21398e6bb-worker-6).
- 2026-12-28 — T2 attempt 3 sent back (band: bigger-scout): service choice reset on every picker open, disabled Send still acts via pointerup, pending Try again survives Close, Try again after not-set-up posts an old run, toolbar off-screen at tablet width with the panel open, Space no longer pans after a panel click; several checks were vacuous. Attempt 4: escalation rung Heavy tier (effort steps used up at Standard), same branch (wc-f1d21398e6bb-worker-7).
- 2026-12-28 — T2 attempt 4 sent back (band: bigger-scout): phone toolbar container blocks drawing beside the idea button; Try again after not-set-up opens the picker instead of repeating the Send (Spec); pair chip order, stale error titles, no retry feedback. Attempt 5: escalation rung Heavy, effort xhigh, same branch (wc-f1d21398e6bb-worker-8). Next rung would be Critical, which needs the user.
- 2026-12-28 — Choice: T2, index.html: toolbar: with the panel open on desktop the toolbar recentres over the board area (`body:has(#ideaPanel.open)`).
- 2026-12-28 — Choice: T2, index.html: result subheading rendered as `<b>` before list items.
- 2026-12-28 — Choice: T2, index.html: services lookup limit is a fixed 10 s page constant.
- 2026-12-28 — Choice: T2, index.html: none ready: picker shows no service chips; the not-set-up message appears on Send.
- 2026-12-28 — Choice: T2, index.html: tests shorten the 90 s limit only through `?ideaTimeoutMs=`.
- 2026-12-28 — Choice: T2, index.html: phone sheets: 84% height for picker/results, shorter mockup heights for thinking and errors.
- 2026-12-28 — Choice: T2, index.html: empty-board error keeps the mockup Close alongside Back to drawing.
- 2026-12-28 — Choice: T2, index.html: decorative ↗ mockup control omitted (no behaviour specified).
- 2026-12-28 — Choice: T2, index.html: when a third service becomes ready, the previous two chosen ids stay selectable as a labelled pair (e.g. "Claude + ChatGPT"); All three stays separate.
- 2026-12-28 — Choice: T2, index.html: Try again keeps the failed run's ids and style across failed lookups; Send with no keys captures the chosen ids and style.
- 2026-12-28 — Choice: T2, index.html: Send with an unavailable chosen service returns to a freshly checked picker.
- 2026-12-28 — Choice: T2, index.html: multi-service result cards repeat the service name in the style badge.
- 2026-12-28 — Choice: T2, index.html: Space and Ctrl/Cmd+Z go to focused panel controls; a pointer press blurs the control so Space pans again.
- 2026-12-28 — Choice: T2, index.html: an unsuccessful HTTP reply whose JSON lacks the kind or message is shown as `ai_error` / "Could not make an idea.".
- 2026-12-28 — Choice: T2, index.html: thinking text names the chosen style.
- 2026-12-28 — Choice: T2, index.html: service options: four equal columns on desktop (pair on a second row), two columns on phones.
- 2026-12-28 — Choice: T2, index.html: while Try again looks up services, the lookup message shows inside the disabled Try again button.
- 2026-12-28 — T2 accepted (band: bigger-scout): attempt 5 (Heavy, effort xhigh); check.mjs 47/47 on my rerun, unit tests pass on the merged branch.
- 2026-12-28 — Verification attempt 1 (gemini-3.8-flash-high): PASS on 34b6d80, no gaps; 0 rare paths.
