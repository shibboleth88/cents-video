# Collector Wall: perilous

Thread "Make perilous Collector Wall video" (user, 2026-12-15). Brief: `docs/collector-wall/BEST_PRACTICES.md`
(the project-files copy `/mnt/project-files/collector-wall/BEST_PRACTICES.md` is newer).

- **Snapshot:** `/mnt/project-files/collectors/snapshots/2026-12-15/` (fetch_log, raw/, replay.json).
  2,085 Walls; 43 claimed, 42 of them by collectors (the artist wallet is the 43rd). All 17 Set counts match `set-counts.php`.
- **Wall:** 3 Cents (#2429 1964-D, #6124 1978, #8305 1959), Pocket Collection, Diamond Hands, Mint Keeper x 3.
  The signature #8305 was picked by the page (highest trait score), not named in the claim.
- **Focus:** every Cent on the Wall was minted by it (25 Mar 2024, block 836261) and never sold. Of the 42
  collector-claimed Walls, perilous is the only one made up entirely of Cents it minted (385 of all 2,085 Walls are, mostly with 1-2 Cents).
- **Figures:** `data/perilous.py --snapshot <dir>` refuses when a sentence of the script stops holding;
  `--control` must print four reds.
- **Script:** `script/voiceover_v0.3.txt` (sent to the user with image options, awaiting picks).
- **Assets:** hires fronts and reverses in `/mnt/project-files/collector-wall/perilous/hires/`; the #8305 3DCENTS turn
  (exported here with `pipeline/export_3dcents.cjs`) in `/mnt/project-files/collector-wall/3dcents/`.
