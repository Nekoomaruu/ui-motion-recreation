# Proven choreography: model/effort popover to chat send

Source: first recreation, 2026-12-31. Reference segment seconds 0-7 of a
TikTok UI video, recreated as a dark desktop chat app. User verdict on v4:
liked it very much. Times are for an 8.0s, 30 fps, 1920x1080 render; scale
proportionally for other durations, keep the order and the holds.

## Beat map

| Time | Camera | Cursor | UI |
| --- | --- | --- | --- |
| 0.00-0.30 | Wide, whole interface, zoom 1.00 | Travels to model pill, bottom right of prompt box | Empty chat, avatar + name pill center, placeholder in prompt box, mic only (no send button) |
| 0.35 | Starts zooming in | Clicks model pill (ripple) | - |
| 0.42-0.90 | Zoom to 1.82x on popover + pill | Moves to slider knob, left end | Effort popover fades/scales in above pill: effort label, model row with chevron, slider with 6 stops, bolt top-left, reset top-right |
| 0.90-1.25 | Hold | Rests on knob, grabs it (knob scales 1.12) | Effort at lowest stop |
| 1.25-2.30 | Hold | Drags knob left to right | Fill gradient blue to purple with stars grows with knob; label steps through stops to Ultra (purple); pill below popover updates in real time |
| 2.30-2.95 | Hold | Moves to bolt icon | "Mode cepat 1.5x" tooltip fades in above popover |
| 3.28 | Hold | Clicks bolt | Bolt turns purple in a tinted tile, 1.5x badge turns purple, pill gains a small bolt |
| 3.72-4.35 | Zoom out to typing framing 1.34x, pan to prompt box | Moves to input area | Popover fades/scales away |
| 4.35-5.00 | Push in to 1.45x | Drifts slowly inside prompt box | Typing starts at 4.45 |
| 4.45-6.15 | Locked still at 1.45x | Near-idle drift | Text typed per character with comma pause and blinking caret; send button pops in as typing starts, mic slides left, clear gap between them |
| 6.10-6.38 | Still | Travels to send button, clicks | - |
| 6.42-6.90 | Pan up, zoom to 1.32x | Moves to center, rests | User bubble appears right-aligned, prompt clears, send button shrinks away, mic slides back right, empty state fades out |
| 6.85-7.30 | Settling | Rest | Assistant output streams in, avatar small, text slightly smaller than bubble |
| 7.32-7.60 | Locked | Rest | Monochrome tool card fades/rises below output: cube outline icon, title, subtitle, grey spinner, thin grey progress line |
| 6.90-8.00 | Locked completely | Rest | Final hold, progress line creeps, spinner turns |

## Camera keys (center x, center y, zoom) in 1920x1080 world

```text
0.00  960 540 1.00    wide
0.30  960 545 1.02    anticipation
0.90 1365 745 1.82    popover close-up
3.80 1355 740 1.84    hold through drag + bolt click
4.35 1110 735 1.34    zoom out to prompt
5.00 1110 742 1.45    typing framing, then locked
6.15 1110 742 1.45    still while typing finishes
6.90 1105 625 1.32    messages
8.00 1105 625 1.32    locked final hold
```

Zoom grammar: popover close-up about 1.8x, typing about 1.45x (closer than
wide, clearly not as close as the popover), messages about 1.3x. The user
explicitly asked for the typing zoom and for it to stay moderate.

## Cursor rules

- One cursor, white arrow with dark outline and soft shadow, about 34px.
- Clicks get a fading ripple ring and a brief 0.88 press scale.
- During a drag the element follows the cursor x exactly; derive the value
  from cursor position so label, fill and pill can never disagree.
- Idle drift is slow and small; tremor stays near half a pixel.
