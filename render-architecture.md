# Render architecture: why text jittered and what fixed it

## The failure, in order

- v1/v2 drew every element directly in screen coordinates, with font size
  multiplied by the camera zoom. As the camera moved, PIL re-rasterized text
  at integer font sizes that stepped 42 -> 43 -> 42, so glyphs changed shape
  and position frame to frame. The user saw text shaking while typing and
  after sending, "like adjusting to the screen".
- v3 added 2x supersampling and fixed text metrics and a still camera during
  typing. Typing improved, but the bubble still shook from second 6 to the
  end, because the camera still panned and zoomed there and text was still
  re-rasterized at changing sizes.
- v4 changed the architecture and the user approved it.

## The fix

- Draw the entire scene in fixed world coordinates (1920x1080 world) on a
  2x canvas (3840x2160) every frame. All layout, font sizes and positions
  are constant in world space; only animated state changes.
- Apply the camera afterwards as one affine image transform of that fixed
  render: `Image.transform((1920,1080), AFFINE, coeffs, BICUBIC)` with
  `a = WS/zoom`, `c = WS*(cx - 960/zoom)`, `f = WS*(cy - 540/zoom)`,
  WS = world scale (2).
- Text then scales like a real camera zooming over a screen: continuous,
  subpixel, no re-rasterization steps.
- Measure text with fixed world-space metrics (measure at 4x font size,
  divide by 4) so bubble widths, pill widths and caret x never depend on
  camera zoom.
- Lock the camera during typing and for the final hold. Even a 0.01 zoom
  creep during reading time reads as the screen adjusting itself.

## Practical notes

- World canvas 2x means the closest zoom (about 1.84x) samples near 1:1,
  staying crisp; wide shots downscale and stay clean.
- A full 8s 30fps render took about 80 seconds with PIL + ffmpeg piping
  raw frames to libx264 (CRF 17). Render stills first; they take seconds.
- Pipe frames to ffmpeg stdin as rawvideo rgb24, mux a synthesized WAV
  (UI clicks, typing ticks, send pop, soft pad) as AAC.
- Keep the render script beside the outputs and version output files
  v1, v2, v3... so each user correction is a small diff, not a rebuild.
