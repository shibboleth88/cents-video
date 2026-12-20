# Collector Wall: perilous

Thread "Make perilous Collector Wall video" (user, 2026-12-15). Brief: `docs/collector-wall/BEST_PRACTICES.md`
(the project-files copy `/mnt/project-files/collector-wall/BEST_PRACTICES.md` is newer).

- **Snapshot:** `/mnt/project-files/collectors/snapshots/2026-12-15/` (fetch_log, raw/, replay.json).
  2,085 Walls; 43 claimed, 42 of them by collectors (the artist wallet is the 43rd). All 17 Set counts match `set-counts.php`.
- **Wall:** 3 Cents (#2429 1964-D, #6124 1978, #8305 1959), Pocket Collection, Diamond Hands, Mint Keeper x 3.
  The signature #8305 was picked by the page (highest trait score), not named in the claim.
- **Focus (v0.3, superseded):** every Cent on the Wall was minted by it (25 Mar 2024, block 836261) and never sold. Of the 42
  collector-claimed Walls, perilous is the only one made up entirely of Cents it minted (385 of all 2,085 Walls are, mostly with 1-2 Cents).
  *User, 2026-12-15 17:21Z:* "let's not highlight that fact about the only mint keeper. rather let's go into the traits of his
  cents. also let's include info about how to claim one's collector wall (via signature on cents.vision/collectors or put in a
  request in the Numismatists discord, which is linked on cents.gallery)". Script v0.5 does all three; Mint Keeper stays only as a badge.
- **Focus (v0.5):** the traits of the three Cents. #8305: notable obsidian (with a grade comparison, #5147 significant, #7823 full),
  notable verdigris, Speckles (95 Cents; 14 with obsidian and verdigris). #6124: Fingerprints (the Traits Atlas bar; 224 Cents).
  #2429: 1964-D, none of the 19 traits (5,306 of 10,000; rare sats not counted as a trait). *Correction:* the 5,259 noted on
  2026-12-15 before this does not reproduce on the snapshot (5,296 with rare sats counted); the script says "just over half", true on both.
- **Figures:** `data/perilous.py --snapshot <dir>` refuses when a sentence of the script stops holding;
  `--control` must print four reds.
- **Script:** v0.3 was sent with image options; `script/voiceover.txt` = v0.5 (289 words).
- **Voice:** eee, eleven_v4, `[thoughtfully] [calm]` on every line (flow rco4YjK1gj6g1CRsiQPu). Two takes; each fetched by URL and
  transcribed with scribe_v1, then `audio/check_heard.py` (now folds "oh five" in a number, "hundred and", cents.gallery).
  Take 2 = text, 294 of 294 tokens; take 1 differs only by the recogniser's "Numismatist's". Control (one word dropped) goes red on both.
  `vo.wav` = take 2, loudnorm I=-16 TP=-1.5 LRA=11 (-17.0 LUFS), 48 kHz mono, padded to 120.00 s.
- **Captions:** `captions/build_cues.py`, 47 cues, text equals the script, no cue spans a cut; `captions/captions.srt`.
- **Pictures:** 21 shots (`timeline/make_timeline.py`). Screens: the Collectors page header and the claim dialog, replayed offline
  from the snapshot with wallet lines hidden and every form field emptied (the dialog pre-fills the claimed name and a message holding
  the full wallet address; see LEDGER); the Traits Atlas Contaminated and Fingerprint pages, live; the cents.gallery footer, live,
  cropped to Contact and Socials so the copper prices are out. No picture captions (user rule 2026-12-01); readouts name the trait
  or grade the narration is on. `CentField` gains an optional `texture` flag (224 Fingerprints Cents at ~40px); other films unchanged.
- **Assets:** hires fronts and reverses in `/mnt/project-files/collector-wall/perilous/hires/`; the #8305 3DCENTS turn
  (exported here with `pipeline/export_3dcents.cjs`) in `/mnt/project-files/collector-wall/3dcents/`.
- **Render v1 (2026-12-15).** `VideoCaptioned`, delivered as `/mnt/project-files/collector-wall/wall-perilous_v1_captioned.mp4`
  with `wall-perilous_v1.srt` (47 cues). Checks run on the rendered file: 1080x1920, 30 fps, 3,600 frames, 120.00 s, AAC 48 kHz;
  full decode with no errors (local and delivered copy; video and audio packet hashes identical); first frame is the Wall card with
  #8305 facing front, last is the credits faded to black. blackdetect (0.3 s, pix 0.10): 0.3 s at 40.8 s (shot fade), 1.8 s at
  109.4 s (the cents.gallery footer is a dark screenshot with small text; content, not an empty stage), 0.6 s into the credits.
  freezedetect (2 s): holds on #8305 before the LIBERTY zoom (2.0 s), on #6124 before the print zoom (2.5 s), on the Mint Keeper
  badge (2.4 s), and the credits (3.6 s). Only long silence: the 5.9 s tail under the credits. -17.1 LUFS.
  Sample stills: 37 frames across all 21 shots rendered with `pipeline/stills_safe.mjs`, all OK after three fixes (empty readout
  caption on the grade shots, a two-line filter caption, the 224-Cent field below the trait floor -> `texture`).
- **Not approved.** Exported and checked; only the user approves a version.
