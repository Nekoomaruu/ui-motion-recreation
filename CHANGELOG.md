# Changelog

How to update this skill: add the new lesson to the matching section of
`SKILL.md` or the matching file in `references/`, then add an entry here with
the date, what changed, and what evidence confirmed it (user verdict, frame
check, probe). Bump the minor version for new lessons, the major version if
the render architecture changes. Never delete a lesson a user verdict
confirmed; supersede it with a dated note instead.

## 1.0.0 - 2026-12-31

- Created from the first UI motion recreation: TikTok reference seconds 0-7
  rebuilt as a dark desktop chat app, full code render (PIL + ffmpeg),
  8.0s, 1920x1080, 30 fps. User verdict on v4: liked it very much.
- Camera grammar: wide, 1.82x popover close-up, drag effort to Ultra,
  fast-mode bolt click, 1.45x typing zoom, pan to messages, locked hold.
- Lessons folded in from user revisions:
  - v2: typing section also zooms, but not as close as the popover zoom;
    send button only appears when text exists, mic alone otherwise, and
    mic/send spacing must not be cramped.
  - v3: status/tool card stays serious and monochrome in dark mode, color
    reserved for the effort element.
  - v4: world-space render + affine camera transform fixes bubble text
    jitter from second 6 to the end; assistant output text smaller than
    the user bubble.
- Published as a personal-use repository with a disclaimer in the README:
  it is tailored to the author's workflow and may not fit others without
  small modifications of their own.
