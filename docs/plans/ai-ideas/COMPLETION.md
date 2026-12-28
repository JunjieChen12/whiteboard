---
slug: ai-ideas
date: 2026-12-28
implemented-by: "T1 server: standard gpt-6-luna (attempts 1-2), standard gpt-6-luna effort xhigh (attempt 3); T2 page: standard gpt-6-luna (attempts 1-2), standard gpt-6-luna effort xhigh (attempt 3), heavy gpt-6.2-sol (attempt 4), heavy gpt-6.2-sol effort xhigh (attempt 5); sub-lead claude-opus-5-5"
verified-by:
  - round: 1
    lane: gemini-3.8-flash-high (top tier)
    checks: gpt-6-luna / gpt-6.2-sol (T1, T2)
---

# Completion Report — Turn drawings into ideas with AI

Written for a hostile reviewer: every claim checkable, no claim without evidence. Line numbers are at commit `1e310f0`.

## Spec coverage

| Spec item | Origin | Implemented at (file:line) | Validated by |
|-----------|--------|----------------------------|--------------|
| ideas.py: services in order claude/openai/gemini, names Claude/ChatGPT/Gemini | this run | `ideas.py:11`, `ideas.py:19`, `ideas.py:33` | `test_ideas.py:38` |
| Keys only from env `ANTHROPIC_API_KEY`/`OPENAI_API_KEY`/`GEMINI_API_KEY`; ready when set and not blank; read at call time | this run | `ideas.py:19`, `ideas.py:33`, `ideas.py:102` | `test_ideas.py:38`, `test_main.py:41` |
| Default models and `WHITEBOARD_*_MODEL` overrides, read at call time | this run | `ideas.py:19`, `ideas.py:102` | `test_ideas.py:44`, `test_ideas.py:92` |
| `services()` returns id/name/ready, never a key | this run | `ideas.py:33` | `test_ideas.py:38`, `test_main.py:41` (real `services()`, fake keys, asserts no key value or key-named field) |
| `ask()` returns title/saw/idea or raises `IdeaError(kind, message)`; urllib only, 60 s timeout | this run | `ideas.py:26`, `ideas.py:102` | `test_ideas.py:44` |
| Claude request (URL, x-api-key, anthropic-version 2026-10-21, body shape, max_tokens 1024) and answer extraction | this run | `ideas.py:102`, `ideas.py:60` | `test_ideas.py:44`, `test_ideas.py:221` |
| ChatGPT request (Responses API, Bearer, input_text + input_image data URL, max_output_tokens 1024); `output_text` else joined output items | this run | `ideas.py:102`, `ideas.py:60` | `test_ideas.py:44`, `test_ideas.py:131`, `test_ideas.py:221` |
| Gemini request (generateContent, x-goog-api-key, inline_data + text, maxOutputTokens 1024); joined parts | this run | `ideas.py:102`, `ideas.py:60` | `test_ideas.py:44`, `test_ideas.py:221` |
| Errors: not_set_up (no network), rejected 401/403, busy 429, unreachable (timeout/DNS/connection, incl. failures while reading a reply), ai_error (other HTTP, 200 without text) with Spec wording; keys never in messages | this run | `ideas.py:46`, `ideas.py:102` | `test_ideas.py:135`, `:143`, `:163`, `:173`, `:183`, `:201`, `:212` |
| Instruction frame + four mode texts | this run | `ideas.py:13`, `ideas.py:39` | `test_ideas.py:102` |
| Answer format: strip fence, JSON object with string title/saw/idea trimmed; else raw as idea; empty = ai_error | this run | `ideas.py:86`, `ideas.py:102` | `test_ideas.py:121`, `test_ideas.py:212` |
| `GET /api/services` → 200 `{"services": services()}` | this run | `main.py:26` | `test_main.py:41` |
| `POST /api/idea`: 413 over 8 MB (client receives it), 400 for each bad input, IdeaError status map, 200 `{service,title,saw,idea}` | this run | `main.py:13`, `main.py:32` | `test_main.py:53`, `:63`, `:72`, `:83` |
| End-to-end route with only `ideas.urlopen` faked: PNG bytes and mode instruction reach the provider; answer returned | this run | `main.py:32`, `ideas.py:9` | `test_main.py:99` |
| Static files keep working | this run (kept) | `main.py:16` | `test_main.py:119` |
| Page: services asked (10 s) on every picker open and before every Try again; "Checking which AI services are available…" | this run | `index.html:388`, `index.html:519` | check.mjs #27, #36, #37, #12 |
| Toolbar button only opens the panel; reopens a running/successful run, else picker | this run | `index.html:166`, `index.html:519` | check.mjs #26, #32, #40 |
| Picker: ready services, All three/Both by count, defaults, choices last until reload, changing sends nothing | this run | `index.html:466` | check.mjs #1–#4, #26, #27, #24, #25 |
| Only the primary button sends; wording per style; disabled during a run | this run | `index.html:466`, `index.html:682` | check.mjs #5, #39, #31, #43 |
| Lookup failed → server error; none ready → not-set-up; no visible ink (alpha > 128) → "Nothing to send yet" + Back to drawing, no request | this run | `index.html:444`, `index.html:536` | check.mjs #28, #35, #37, #41 |
| Picture: whole drawing on separate canvas, eraser only on drawn strokes, bbox + half size + 32 margin, ≤1568 px and ≤2×, white, PNG, independent of pan/zoom | this run | `index.html:536` | check.mjs #29, #34, #41 |
| Run: one request per service in order, sequential, 90 s per request (incl. body), next starts after any outcome | this run | `index.html:365`, `index.html:682` | check.mjs #31, #33 |
| Result screen: header, badge, title, What I saw, The idea; "- " lists; ":" subheading rule; textContent only; empty title/saw omitted | this run | `index.html:579` | check.mjs #29, #30 |
| Several services: frame, header, running/finished intros, chips, full results while running, "other results" line only when another is ready | this run | `index.html:617` | check.mjs #31, #40 |
| Errors: "Couldn't make an idea" + message, Try again (fresh lookup, same chosen ids, fresh picture, else picker), Try another style, Close | this run | `index.html:444`, `index.html:519` | check.mjs #6–#14, #35, #38, #40 |
| Close only hides; run continues; toolbar brings results back; new run replaces | this run | `index.html:617`, `index.html:682` | check.mjs #32 |
| Existing behaviour kept: drawing, pen/eraser/colour/size, undo button + Ctrl/Cmd+Z, clear, two-finger pan/pinch, wheel zoom, Space/middle drag, zoom % reset, toolbar pointerup button 0, one finger draws | pre-existing (shared `onPress` now also ignores disabled elements, `index.html:317`) | `index.html` | check.mjs #42, #44, #46, #15–#22 |
| Look and layout follow the 18 agreed mockups, desktop and phone | this run | `index.html` | check.mjs #47 captures; screenshots listed below |

## Deviations from plan

- **Browser check server.** The 47 browser checks run against a fake HTTP server implementing the `main.py` routes contract (`/tmp/wc-1000/eb89e286380d/ai-ideas-build/page-check/fake_server.py`, serving this worktree's `index.html`), not `main.py` with `ideas` faked, because the page and server were built in parallel. To cover the real routes, the sub-lead also ran the real `main.py` with only `ideas.services`/`ideas.ask` faked (`/tmp/wc-1000/eb89e286380d/ai-ideas-build/integ/serve.py` + `integ.mjs`): All three run end to end (evidence below).
- **Pair option.** When "Both" was chosen and a third service later becomes ready, the picker keeps the two chosen services as a labelled pair option (e.g. "Claude + ChatGPT") beside "All three", so the highlighted option is what Try again sends. The Spec lists only single services and the all option; this was the worker's answer to "the picker must show what will be sent" (Log: Choice, T2).
- **Error fallback.** An unsuccessful server reply whose JSON lacks a kind or message is shown as `ai_error` / "Could not make an idea." (not specified).
- The browser checks live outside the repository (scratch paths above); the project has no JavaScript test setup and the Spec names no file for them.
- Other undecided points are logged as `Choice` lines in PLAN.md's Log.

## Routers

None — this change moved no ownership and no router named a file it touched (the project has no `AGENTS.md`/`CLAUDE.md`).

## Validation evidence

### `python3 -m unittest test_main test_ideas -v` at `1e310f0`

```
ok
ok
ok
ok
ok
ok
ok
ok
test_answer_formats_and_provider_extraction (test_ideas.IdeasTests.test_answer_formats_and_provider_extraction) ... ok
test_default_models_and_blank_override (test_ideas.IdeasTests.test_default_models_and_blank_override) ... ok
test_empty_answer_is_ai_error (test_ideas.IdeasTests.test_empty_answer_is_ai_error) ... ok
test_exact_provider_error_messages (test_ideas.IdeasTests.test_exact_provider_error_messages) ... ok
test_http_and_network_errors (test_ideas.IdeasTests.test_http_and_network_errors) ... ok
test_http_error_body_transport_failure_is_unreachable (test_ideas.IdeasTests.test_http_error_body_transport_failure_is_unreachable) ... ok
test_invalid_key_rejected_before_network_and_echo_redacted (test_ideas.IdeasTests.test_invalid_key_rejected_before_network_and_echo_redacted) ... ok
test_malformed_successes_are_ai_errors (test_ideas.IdeasTests.test_malformed_successes_are_ai_errors) ... ok
test_missing_key_never_calls_provider (test_ideas.IdeasTests.test_missing_key_never_calls_provider) ... ok
test_modes_have_specific_instruction_text (test_ideas.IdeasTests.test_modes_have_specific_instruction_text) ... ok
test_openai_top_level_output_text (test_ideas.IdeasTests.test_openai_top_level_output_text) ... ok
test_provider_parts_join (test_ideas.IdeasTests.test_provider_parts_join) ... ok
test_requests_answers_and_model_overrides (test_ideas.IdeasTests.test_requests_answers_and_model_overrides) ... ok
test_services_order_and_ready_environment (test_ideas.IdeasTests.test_services_order_and_ready_environment) ... ok
test_surrounding_key_spaces_are_stripped_before_request (test_ideas.IdeasTests.test_surrounding_key_spaces_are_stripped_before_request) ... ok
Ran 23 tests in 0.554s
OK
```

### Browser checks (Chromium, 1280×800 and 390×844 touch, plus 320–1280 widths) at `1e310f0`

`cd /tmp/wc-1000/eb89e286380d/ai-ideas-build/page-check && NODE_PATH=/home/junjie/.npm/_npx/9833c18b2d85bc59/node_modules node check.mjs`

```
PASS remember and send openai of 2
PASS remember and send all of 2
PASS remember and send all of 3
PASS Both remains labelled when Gemini joins
PASS disabled Send ignores pointerup during and after failed lookup
PASS pending retry cancelled by .idea-close
PASS pending retry cancelled by [data-action=picker]
PASS pending retry cancelled by #ideaButton
PASS no keys after Claude success retries the new ChatGPT story only
PASS no keys on Send with ChatGPT still unavailable refreshes without posting
PASS no keys on Send with no selection refreshes picker on retry
PASS multi-service retry shows checking once and resets error title
PASS multi-service retry on a cleared board resets the empty title
PASS failed retry lookup keeps original request
PASS toolbar hit targets 320
PASS toolbar hit targets 390
PASS toolbar hit targets 600
PASS toolbar hit targets 601
PASS toolbar hit targets 768
PASS toolbar hit targets 1024
PASS toolbar hit targets 1280
PASS pointer choice releases Space for pan
PASS keyboard selection retains focus
PASS equal columns for 1 ready
PASS equal columns for 2 ready
PASS picker choices and close send no POST; choices update visibly
PASS picker services reflect ready count and refresh each open
PASS empty board exact heading and Back to drawing return to picker without POST
PASS draw pixels render, PNG covers drawing, and structured result is text
PASS result title, saw and idea render as text instead of markup
PASS all-three requests are sequential, busy controls hidden, errors and full results render
PASS close × and body Close hide panel; toolbar reopens ongoing run without stale render
PASS request timeout covers response body and advances sequential queue
PASS whole-board PNG includes distant strokes and is independent of pan and zoom
PASS lookup failure Try again reopens picker and never sends stale services
PASS Try another style performs a fresh lookup; missing selected services reset to first ready
PASS lookup recovery through none-ready then ready retries without page reload
PASS retry refreshes services and asks only the prior selected services
PASS style-specific primary button wording matches all four styles
PASS failed single service can return to picker from error and all-error run offers no stale results
PASS same-size eraser removes ink and empty state sends nothing
PASS regressions: pen, colour, size, draw pixels, undo button, Ctrl+Z, clear, wheel zoom with stroke, Space drag, reset and pointerup button 0
PASS keyboard Enter activates focused Send
PASS touch drag 40 px left of the phone idea button paints ink
PASS phone toolbar buttons do not overlap; touch open, picker, send, result at 390×844
PASS two-finger pinch zooms without drawing; a later single touch draws once
PASS capture all 18 live page states at mockup sizes
RESULT 47 passed, 0 failed
```

### Real `main.py` with only `ideas` faked (sub-lead integrated check) at `1e310f0`

`python3 /tmp/wc-1000/eb89e286380d/ai-ideas-build/integ/serve.py <worktree> 8792` then `node integ.mjs http://127.0.0.1:8792/` (draw, picker, All three, send; fake ChatGPT unreachable):

```
{"posts":["claude","openai","gemini"],"errors":[],"ok":true}
exit 0
```

### Keys stay on the server

`grep -rn "API_KEY" index.html main.py` prints nothing.

### Screenshots

The 18 captures at mockup sizes from `1e310f0` are in `/tmp/wc-1000/eb89e286380d/ai-ideas-build/final-shots/` (`mockup-<name>-v2.png`, one per row of the Spec's Mockups table). The sub-lead compared the phone picker, phone closed, phone key error, phone All three result, desktop picker and desktop empty error against the mockups by eye. The remaining differences listed in `reports/T2.md` are the existing toolbar's text labels (the mockups use icons) and the mockups' sample mind map (the page shows the user's own drawing).

### Check Once Built

None in the plan.

## Known gaps / residual risks

- Real provider calls are not live-tested: no AI keys exist on this machine. URLs, headers, bodies and model ids come from the thread's research and are covered only by faked `urlopen` tests.
- The browser checks are scratch files outside the repository and will not survive a machine cleanup.
- The comparison checkpoint for T2's screenshots shows the entries as unavailable; supplying them through intake was refused. The captures are at the path above.

## Remediation rounds

None. Verification attempt 1 (gemini-3.8-flash-high) on `34b6d80`: VERDICT PASS, no gaps. It ran the unit tests (23 OK) and its own Playwright checks against the real `main.py` with only `ideas` faked, and compared the phone and desktop screenshots with the mockups (`/tmp/wc-1000/ed67ae438c22/wc-scratch-HdcNVP/shots/`). Non-blocking notes it made: unused `import http.client` in `main.py`; `Math.ceil` in `makeImage()` could rarely give 1569 px; an empty OpenAI `output_text` does not fall back to `output[]`; small cosmetic differences from the mockups (no mini spinner, "Waiting for the previous service to finish." wording, error text colour, no ↻ glyph).
