# Recreate UI motion videos

- Use this skill when the user shares a reference video of an app interface and wants the same camera movement, zoom, cursor, typing and motion animation recreated in a different interface, rendered fully with code.

- Treat the reference segment the user names (for example seconds 0-7) as the choreography to match, and swap only the identity they specify: app skin, avatar, model name, effort mode, typed text, output text and status bubble.

- Keep this skill updatable: when a later video teaches a new move or the user corrects a detail, append the lesson to the matching section, bump the version in `CHANGELOG.md`, and never delete a lesson that a user verdict confirmed.

## Study the reference before building

- Download the reference file itself when the user allows it, for example a TikTok link through ssstik.io/ssstiktok into the workspace, instead of designing from a thumbnail or a scrubbed player.

- Probe the file first for resolution, fps, duration and audio, then extract contact sheets at 2 fps and 4 fps with burned-in timestamps over the named segment.

- Read the contact sheets frame by frame and write the beat map before coding: framing at each half second, when the camera zooms or pans and how fast, where the cursor goes, what it clicks or drags, when text is typed and at what speed, and when popovers, bubbles and status layers appear.

- Note the small causal details, not just the big moves: a slider label changing at each stop, a pill under a popover updating in real time, a tooltip appearing on hover, a bolt icon turning purple after a click, a send button activating only once text exists.

- Verify browser or secondhand reports against the downloaded frames, because scrubbed timings are approximate and easily off by a second or more.

## Choreograph camera, cursor and motion

- Build one shared timeline for camera, cursor and UI state, with keyframes for camera center and zoom and for cursor position, interpolated with smoothstep easing between keys.

- Follow the proven zoom grammar from the first recreation: open wide on the whole interface, zoom in fast and close on the control being used (about 1.8x for a model/effort popover), hold still while the action completes, zoom back out to a moderate typing framing (about 1.45x, closer than wide but not as close as the popover), then pan up to the messages and lock the camera completely for the final hold.

- Move the camera to the next action, and let the action complete during the hold; never type, drag or reveal the payoff while the camera is still travelling.

- Drive the cursor like a hand: travel, brief rest, click with a small ripple and press scale, drag with the grabbed element locked to the cursor position so cause and effect stay glued together.

- Keep cursor tremor almost invisible, around half a pixel and slow; visible tremor reads as jitter, not as a hand.

- Type text per character at the reference pace with natural weighting, faster on spaces and a small pause after commas, with a blinking caret at the end.

- Stream the assistant output character by character, then reveal the status or tool layer below it with a fade and slight rise, never a bouncy pop.

## Render without jitter

- Draw the whole scene in fixed world coordinates at 2x scale every frame, then apply the camera as one smooth affine image transform of that fixed render.

- Never re-rasterize text at changing sizes while the camera moves; that was the root cause of shaking bubble text in the first recreation, and supersampling alone did not fix it.

- Measure text with fixed world-space metrics independent of camera zoom, so bubble widths, pill widths and caret positions never shift while the camera pans.

- Hold the camera perfectly still during typing and during the final message hold; a slow creep zoom during reading time looks like the screen adjusting itself.

- Render at 30 fps, 1920x1080 for landscape references, matching the reference aspect instead of forcing vertical.

## Recreate the interface faithfully

- Rebuild the target app's real chrome from the user's screenshot or supplied assets: sidebar, top bar, avatar, name pill, prompt box, placeholder text in the user's language.

- Crop supplied avatar or logo assets from the user's own screenshot when that is what they gave, and clean overlaps such as a name pill crossing the avatar's bottom edge.

- Show the send button only while text exists; with an empty input show only the voice-record button, slide the mic left as the send button pops in when typing starts, keep clear space between them, and remove the send button again after sending.

- Keep dark mode monochrome and serious for status and tool layers: dark card, grey outline icon, grey spinner, thin grey progress line; reserve color for the one element the reference makes colorful, such as the effort slider gradient and its Ultra label.

- Size the assistant output text to balance the user's bubble, slightly smaller than the bubble text, never larger.

- Sync every dependent label in real time during a drag: popover title, model row and the pill under the popover all change together at each stop.

- Invent no private details for decoration; generic sidebar entries are safer than the user's real chat titles in a video they may publish.

## Audio

- Synthesize quiet UI sounds instead of reusing the reference track: soft clicks on real clicks, faint typing ticks, a send pop, a status pop, and a low original pad underneath.

- Keep the mix gentle, around -30 dB mean, so the video works with or without a caption track the user adds later.

## Verify and deliver

- Render stills at the key beats first and inspect them as a contact sheet before the full render; layout mistakes are cheap there and expensive after.

- After rendering, probe duration, resolution, fps and audio, and extract a timestamped contact sheet from the finished file itself, not from the render script's intentions.

- Watch for the known failure modes by second: text jitter while typing or after sending, cramped mic and send buttons, a send button visible with empty input, colorful status cards in dark mode, output text larger than the bubble.

- Deliver the video file in the same message that says it is ready, name what was matched from the reference, and invite the user to name a specific second for any correction.

- Version every revision as a new file (v2, v3, v4) and keep the render script beside the outputs, so a correction re-renders from the same timeline instead of starting over.

- Accept the user's verdict plainly, including praise; record confirmed lessons in this skill and in `CHANGELOG.md` so the next recreation starts from them.
