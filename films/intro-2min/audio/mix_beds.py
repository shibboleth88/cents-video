"""Mix Chang's sound works under and between the narration: audio/vo_voice.wav + audio/beds/*.wav -> audio/vo.wav
(shibboleth 2026-12-01: "Let's use audio clips from the uploaded Boom Propaganda and White Albums composite album").

- White Albums composite (from 9:50) under the We Buy White Albums clips, "who had built a body ... as a practice",
  low under the voice.
- The coins sound (shibboleth's upload, 2026-12-01) alone over the title card, before the first word.
- Boom Propaganda under Class of 2008, "and the systems that grow from it.", rising in the clear in the 1.8 s hold after
  "it." and gone before "A copper cent struck".
Each bed is first brought to about -23 dBFS RMS, then set UNDER dB (under speech) or CLEAR dB (in the hold) with short fades.
Times come from script/alignment.json, so the beds move with the take.

    python3 -I films/intro-2min/audio/mix_beds.py   (from the repo root, after build_vo.py)
"""
import json, pathlib, re, subprocess, sys
F = pathlib.Path(__file__).resolve().parents[1]
W = json.load(open(F / "script/alignment.json"))["words"]
UNDER, CLEAR, FADE = -11.0, -3.0, 0.35
norm = lambda s: re.sub(r"[^a-z0-9 ]", " ", s.lower().replace("-", " ")).split()
flat = [(t, k) for k, w in enumerate(W) for t in norm(w["word"])]
def at(ph, end=False):
    n = norm(ph); hits = [k for k in range(len(flat) - len(n) + 1) if [x[0] for x in flat[k:k + len(n)]] == n]
    if len(hits) != 1: sys.exit(f"phrase {ph!r} found {len(hits)} times")
    return W[flat[hits[0] + len(n) - 1][1]]["end"] if end else W[flat[hits[0]][1]]["start"]
# (bed, start, end, [(t0, t1, dB) ...] gain plateaus; between plateaus the gain ramps)
wa0, wa1 = at("who had built a body") - 0.25, at("collecting as a practice", True) + 0.15
bp0, it_end, nxt = at("and the systems that") - 0.2, at("grow from it.", True), at("A copper cent struck")
# The opening's coins sound (shibboleth 2026-12-01), from 0 s with a hard start, alone before the voice (build_vo.py LEAD 4.3 s).
coins_len = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                  str(F / "audio/beds/coins_falling.wav")], capture_output=True, text=True).stdout)
if coins_len > W[0]["start"] - 0.1: sys.exit(f"coins sound ({coins_len:.2f} s) would run into the first word")
OPEN = 0.0
BEDS = [("coins_falling", 0.0, coins_len, [(0.0, coins_len - 0.05, OPEN)]),
        ("wa_composite", wa0, wa1 + FADE, [(wa0 + FADE, wa1, UNDER)]),
        ("boom_propaganda", bp0, nxt + 0.2, [(bp0 + FADE, it_end, UNDER), (it_end + 0.15, nxt - 0.35, CLEAR)])]
# Mixed in numpy, not with an ffmpeg volume expression: v1 of this script used one and the beds came out about 12 dB
# below their plateaus (measured: -38.9 dB in the clear hold where -27 was meant). The gain here is computed per sample.
import numpy as np
SR = 48000
def pcm(path):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                                        capture_output=True, check=True).stdout, np.float32).astype(np.float64)
def lufs_ish(x):
    """K-weighting is skipped: the beds are set by RMS to the level a -23 LUFS programme has (about -23 dBFS RMS)"""
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)
voice = pcm(F / "audio/vo_voice.wav"); out = voice.copy()
for name, t0, t1, plats in BEDS:
    b = pcm(F / f"audio/beds/{name}.wav")[: int((t1 - t0) * SR)]
    b = b * 10 ** ((-23 - lufs_ish(b)) / 20)
    t = t0 + np.arange(len(b)) / SR
    pts = [(t0, -80.0)]
    for a, c, g in plats: pts += [(a, g), (c, g)]
    pts.append((pts[-1][0] + FADE, -80.0))
    g_db = np.interp(t, [p[0] for p in pts], [p[1] for p in pts], left=-80, right=-80)
    i0 = int(round(t0 * SR)); seg = b * 10 ** (g_db / 20)
    out[i0:i0 + len(seg)] += seg[: len(out) - i0]
    print(f"{name}: {t0:.2f} to {t1:.2f} s, plateaus {[(round(a, 2), round(c, 2), g) for a, c, g in plats]}")
peak = np.max(np.abs(out))
if peak > 0.99: sys.exit(f"REFUSING: the mix clips (peak {peak:.3f})")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f64le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "pcm_s16le", str(F / "audio/vo.wav")],
               input=out.astype(np.float64).tobytes(), check=True)
d = lambda p: float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout)
a, b2 = d(F / "audio/vo_voice.wav"), d(F / "audio/vo.wav")
if abs(a - b2) > 0.05: sys.exit(f"vo.wav is {b2:.2f} s, the voice {a:.2f} s")
print(f"vo.wav {b2:.2f} s, peak {peak:.3f}")
