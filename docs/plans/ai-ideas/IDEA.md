---
slug: ai-ideas
status: confirmed   # draft | confirmed
mode: two-part   # thorough | two-part | proof-of-concept
created: 2026-12-28
---

# Turn drawings into ideas with AI

## What we're building

A "Turn this into an idea" button on the whiteboard. Pressing it sends a picture of what
is on the board to an AI that can read images, and the idea it comes up with appears in a
side panel. You choose what kind of idea you want first: a product idea, a story or scene,
a plan or flowchart, or an explanation of your diagram.

## Why — the problem

The whiteboard lets you sketch, write and draw diagrams, but the drawing stays a drawing.
The point of the project is to turn rough sketches into ideas you can use, and nothing
does that yet.

## What good looks like

- You draw something (boxes and arrows, a sketch, some words), pick a kind of idea and
  press the button.
- Within a short wait, a side panel shows what the AI saw and the idea it made from it,
  in the style you picked.
- It works from a phone and a computer, over the same address you already use.
- If something goes wrong (no AI key set up, the AI is unreachable, the board is empty),
  the panel says so plainly instead of hanging.
- Your AI key stays on the server; it is never sent to the browser.

## Not doing

- Picking just part of the board to ask about (a later round).
- Chatting back and forth about the idea (a later round).
- Putting the idea back on the board as a note, or tidying the drawing (a later round).
- Recognising shapes live as you draw.
- Saving the board or the ideas.
- Logins or accounts.

## Constraints

- Runs on the existing Ubuntu server with Python, started with `python3 main.py <port>`,
  and reached over the home network or Tailscale with no login.
- Each button press calls a paid AI service, so it only runs when you press it.
