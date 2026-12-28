---
slug: ai-ideas
status: planning   # planning | ready-for-review | approved | implementing | verifying | done
created: 2026-12-28
---

# Turn drawings into ideas with AI

**Idea:** `IDEA.md` — what this is for and why, in plain language. Read it first.

## Open Questions

### Q2: Agree the mockups
- **Context:** The button, kind-of-idea picker and side panel are new things you see, on phone and computer.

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

## Spec

(Grows as decisions land.)

## Deferred

| # | Item | Why it can wait | Source | Notes for the follow-up |
|---|------|-----------------|--------|-------------------------|

## Accepted Risks

| Risk | Why accepted | Round |
|------|--------------|-------|

## Review Rounds

## Implementation Tasks

| # | Objective | Ownership boundary | Lane | Session id | Validation | Status |
|---|-----------|--------------------|------|-----------|------------|--------|

## Log
