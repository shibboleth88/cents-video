# Cent #6875, the cracks (Instagram)

shibboleth asked on 2026-12-01 for an animation that zooms in and pans down the
cracks on the right of Cent #6875's obverse: first the long crack, then the
short one. It is for Instagram: vertical 1080x1920, 30 fps, no narration, no
sound, no captions.

- Source: the 1050 px front (`collector-wall/highres/6875.webp`, the same file
  as cents.vision `pics/frontswebp/6875.webp`), cut out on black.
- Path: `review_path_v1.jpg`, sent before rendering. Long crack (1) from under
  the S of TRUST through the 1 of 1967 to the rim; short crack (2) from the rim
  at the T of TRUST, bending right to the rim. Traced by eye on enlarged crops;
  coordinates are in `render.py`.
- Render: `python3 films/crack-6875/render.py` (`--still` redraws the sheet).

## v1, 9.6 s (2026-12-01)

Timings from shibboleth, 2026-12-01 8:19 PM ET: 0.3 s on the full obverse,
3 s on the long crack, 1.3 s on the short one. Read as the time on each; the
end hold is folded into the 1.3 s. Unchanged from the plan: zoom-in 2.2 s, the
glide between the cracks 2.0 s, black tail 0.8 s. Not approved yet.

Checks on the file: h264 High, yuv420p, 1080x1920, 30 fps, 288 frames, 9.60 s;
decodes with no errors. First frame is the full obverse (mean luma 42.5), last
frame black (luma 0). blackdetect: one run, 8.80 s to the end (the tail).
freezedetect (d=0.25): the 0.33 s opening hold, which is the control, and the
black tail; nothing else.
