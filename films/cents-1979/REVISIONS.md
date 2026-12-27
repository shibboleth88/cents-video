# All the 1979 Cents (Instagram)

shibboleth asked on 2026-12-27 for an animation of all of the 1979 Cents:
15 to 20 seconds at most, around 10 seconds if that makes sense. Vertical
1080x1920, 30 fps, no narration, no sound, no captions, as for the #6875
cracks film.

- Cents: every Cent dated 1979 in the Sep 2026 trait export, any mint mark.
  640 of them: 594 with no mint mark, 46 D. 640 is also the figure recounted
  from the 9 Nov 2026 cents.vision snapshot (One Cent #1328 notes).
- Source: the 1050 px fronts, `cents.vision/pics/frontswebp/<n>.webp`
  (cleared by Martin Lehnen), cut out on black with the repo's 40.5 % circle
  around each image's measured centre. Fronts only.
- Shape: the first-numbered 1979 Cent (#14) fills the frame. The camera pulls
  back while the other 639 arrive around it in CENTS number order, filling
  outward, and they end as one 20 x 32 wall (640 cells, one per Cent). A slow
  drift keeps the end hold from freezing. Fade to black.
- Render: `python3 films/cents-1979/render.py --fetch` (once), then
  `python3 films/cents-1979/render.py` for the MP4 or `--still` for the
  review sheet. Fronts are read from `FRONTS_1979` (default
  `/home/user/work/fronts1979`).

## v1, 10.0 s (2026-12-27)

Timeline: 0.4 s on #14 alone, pull-back 0.4 to 7.2 s, the last corner Cents
arrive by 7.8 s, the full wall until 9.0 s, fade to 9.5 s, black to 10.0 s.
Not approved yet.

Checks on the file: h264 High, yuv420p, 1080x1920, 30 fps, 300 frames,
10.00 s, video stream only; decodes with no errors. First frame is #14
(mean luma 40.5), last frame black (luma 0). blackdetect: one run, 9.43 s to
the end (the tail). freezedetect (d=0.25): the 0.47 s opening hold, which is
the control, and the black tail; nothing else. Coins counted cell by cell in
the frame at 8.9 s: 640 of 640; the same counter on the frame at 6.0 s, before
the corners fill, finds 541, so it can go red.

An alternative order was tried and dropped: sorting by brightness, brightest
at the centre, gave no visible gradient across these 640 surfaces.

# Flipbook: every 1979 Cent, one after another

shibboleth asked on 2026-12-27, after v1: "each one flashing on, just a
progression of all of them shown quickly." `flipbook.py`.

- Each Cent is on screen for one frame, in CENTS number order, the same size
  (960 px coin) and in the same place. The fronts are centred and upright, so
  the design holds still and only the surface changes. Opening: #14 alone for
  0.4 s, then a short ramp (the next nine Cents for 0.2 s down to 0.03 s
  each) into one Cent a frame. Cut to black for 0.5 s at the end.
- Two frame rates. 60 fps: 12.15 s, every Cent gets its own frame. 30 fps:
  22.67 s. Instagram's playback rate is not documented by Meta. Third-party
  guides say uploads up to 60 fps are accepted, and one says playback shows at
  most 30 fps, which would drop every other Cent from the 60 fps file.
  Unverified until there is a test post.
- Flashing: the mean relative luminance of the coin runs 0.10 to 0.27 across
  the 640. Between consecutive Cents the median change is 0.023. Only 5 of
  639 changes reach 0.10, the WCAG general-flash step. They are isolated, so
  no second holds more than three flashes. This is a coin-average proxy;
  small patches such as verdigris or drips can change more locally.
- The MP4s (46 MB and 59 MB) are in project files `cents-1979/`, not in git.
  `*_frames.tsv` lists the first frame of each Cent.

## Flipbook v1 (2026-12-27)

Checks on both files: h264 High, yuv420p, 1080x1920, video only, decode with
no errors. 60 fps: 729 frames. 30 fps: 680 frames. blackdetect: only the
0.5 s tail. freezedetect (d=0.1): exactly the opening hold and the three
ramp steps longer than 0.1 s, then nothing until the tail. Each Cent's slot
was matched against all 640 expected images: 640 of 640 in order, 640
distinct, in both files. The same matcher against an off-by-one expectation
scores 0 of 640, so it can go red. Not approved yet.
