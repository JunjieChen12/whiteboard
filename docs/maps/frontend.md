# Frontend map

Checked against commit `7772ac59a8e95db61318e0556cb2ad40663586f3` (`origin/main`). Covers `index.html`.

## Flow

The page creates one full-window canvas and keeps completed strokes as `{color, size, erase, points}` in board coordinates; the view separately stores pan offsets and zoom scale (`index.html:39-53`). Pointer-down converts the screen point to board coordinates and starts a stroke, pointer-move appends converted points, and pointer-up keeps it (`index.html:112-136`, `index.html:138-160`, `index.html:162-169`). Every redraw clears the canvas, applies the device-pixel-ratio and view transform, and paints all strokes (`index.html:81-92`). Pan and zoom update the view before redrawing (`index.html:94-100`, `index.html:138-154`, `index.html:172-177`).

To send a board image, a new action can snapshot the rendered canvas, but the existing page has no image export or network request path. The canvas rendering contains the strokes; the dotted grid is a CSS background on the canvas (`index.html:22-25`, `index.html:81-92`). The visible UI is a toolbar plus the canvas, with button behavior wired through `onPress` (`index.html:30-39`, `index.html:184-196`).

```text
pointer input -> board-coordinate strokes -> redraw with view transform
                                          -> rendered canvas
toolbar action --------------------------> tool / undo / clear / reset view
```

## Not checked

- Browser compatibility and canvas size or image encoding limits.
- Any future request payload format, loading state, or side-panel behavior; none exists in this page today.
