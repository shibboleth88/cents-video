"""Build audio/vo.wav and script/alignment.json for the CENTS introduction film (copied from films/onecent-189/audio/build_vo.py,
which documents the method: holds go in pauses that ffmpeg finds, loudness to -16 LUFS, end pad for the end card and credits).
Holds here: 'nothing."' for the run of many Cents, "runs." the network, "Cent." the people, "it." the UCCA title wall,
'value."' the statement, "color." the three Cents, "time." the living system, before the collectors.

    python3 -I films/intro-2min/audio/build_vo.py [--take N] [--dry]   (from the repo root)
"""
import json, pathlib, re, subprocess, sys
F = pathlib.Path(__file__).resolve().parents[1]
TAKE = int(sys.argv[sys.argv.index("--take") + 1]) if "--take" in sys.argv else 1
DRY = "--dry" in sys.argv
SRC = F / f"audio/v1_take{TAKE}.mp3"
WORDS = [w for w in json.load(open(F / f"audio/v1_take{TAKE}_words.json"))["words"]
         if w["type"] == "word" and not w["text"].startswith("[")]
CUTS = []
# A hold is (word, seconds) or (word, seconds, n) for the n-th time the word is spoken.
# "sixty-seven." holds the opening card until the 150-frame turn has settled (it ends at frame 184, 6.13 s);
# "stamp." the concept card; "apart." (1) the face and metal chips; "seventeen," lets the Chang quote card come
# up before "was like buying"; 'cent."' the lit card; "apart." (2) the coin; "Copper." the block; 'object."' and
# "both." the Groys two-up; "state." (1) the push-in; "head." and "collar." the trait zooms; 'films".' the Atlas;
# "state." (2) the dissolve with #4421; "it." the collector cards; "Cent." the closing turn (150 frames).
# v2 (shibboleth 2026-12-01): "it." holds 1.8 s, so Boom Propaganda is heard in the clear over Class of 2008 (mix_beds.py).
HOLDS = [('nothing."', 1.0), ("runs.", 0.3), ("Cent.", 0.6), ("it.", 1.8), ('value.', 0.4), ("color.", 0.4), ("time.", 0.6)]
CLIPS = []
COMMA_HOLDS = set()
END_PAD = 8.0     # the end card and the credits
LEAD = 4.3        # silence before the first word: the title card with the melting cent sign and the coins sound (4.05 s)
                  # (shibboleth 2026-12-01 20:31Z: "put the uploaded audio with that, and start the voiceover after that").
                  # v1 and v2 led 0.8 s.

# scribe word ENDS run ~0.4 s into the following pause on v4 takes (seen by the #2616 thread, confirmed here:
# 9 of 15 gap midpoints fell on the next word's attack). So each edit point is the middle of a pause that
# ffmpeg silencedetect finds between the word's start and the next word's end; it refuses if there is none.
_out = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(SRC), "-af", "silencedetect=n=-35dB:d=0.2", "-f", "null", "-"],
                      capture_output=True, text=True).stderr
_st = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", _out)]
_en = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", _out)]
SILENCES = list(zip(_st, _en))
if len(SILENCES) < 10: sys.exit(f"FLOOR: only {len(SILENCES)} pauses detected")

def gap_after(i):
    lo, hi = WORDS[i]["start"], WORDS[i + 1]["end"]
    hits = [(a, b) for a, b in SILENCES if lo < a and b < hi]
    if len(hits) != 1:
        if FALLBACK: return None
        sys.exit(f"REFUSING: {len(hits)} pauses after {WORDS[i]['text']!r}")
    return (hits[0][0] + hits[0][1]) / 2
FALLBACK = False

edits = []   # (source time, kind, value): kind "cut" value = end time, "hold" value = seconds
removed = set()
import numpy as np
_pcm = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(SRC), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                                    capture_output=True, check=True).stdout, np.int16).astype(float) / 32768
def quiet_after(i):
    lo, hi = int(WORDS[i]["start"] * 100), int(WORDS[i + 1]["end"] * 100)
    q = [20 * np.log10(np.sqrt(np.mean(_pcm[k * 160:(k + 1) * 160] ** 2)) + 1e-9) < -35 for k in range(lo, hi)]
    best, run, start = (0, 0), 0, 0
    for k, v in enumerate(q):
        run, start = (run + 1, start) if v else (0, k + 1)
        if run > best[0]: best = (run, start)
    if best[0] < 15: sys.exit(f"REFUSING: no quiet run of 150 ms after {WORDS[i]['text']!r}")
    return (lo + best[1] + best[0] / 2) / 100
QUIET_USED = []
# v7: a cut edge may sit at a comma with no 0.2 s pause ("forty-four,"); it then goes in the longest quiet run,
# like a hold, and is recorded in QUIET_USED.
def edge(i):
    global FALLBACK
    FALLBACK = True; t = gap_after(i); FALLBACK = False
    if t is None: t = quiet_after(i); QUIET_USED.append(WORDS[i]["text"] + " (cut)")
    return t
for a, b, last in CUTS:  # (none in #1867)
    hits = [i for i in range(len(WORDS) - 1) if WORDS[i]["text"] == a and WORDS[i + 1]["text"] == b]
    if len(hits) != 1: sys.exit(f"REFUSING: cut start {a} {b} found {len(hits)} times")
    i0 = hits[0]; i1 = next(j for j in range(i0, len(WORDS)) if WORDS[j]["text"] == last)
    edits.append((edge(i0 - 1), "cut", edge(i1))); removed |= set(range(i0, i1 + 1))
for text, secs, *nth in HOLDS:
    hits = [i for i, w in enumerate(WORDS) if w["text"] == text and i not in removed]
    if nth: hits = hits[nth[0] - 1:nth[0]]
    elif len(hits) != 1: sys.exit(f"REFUSING: hold word {text!r} occurs {len(hits)} times")
    if len(hits) != 1: sys.exit(f"REFUSING: hold word {text!r} occurrence {nth} not found")
    # #1264: this take often leaves under 0.2 s between sentences; then the hold goes in the longest quiet
    # run (at least 150 ms, the comma rule), and the fallback is recorded.
    FALLBACK = True
    t = None if text in COMMA_HOLDS else gap_after(hits[0])
    FALLBACK = False
    if t is None: t = quiet_after(hits[0]); QUIET_USED.append(text)
    edits.append((t, "hold", secs))
CLIP_AT = []
for text, nth, lead, path, tail, gain, wpath, quoted in CLIPS:
    hits = [i for i, w in enumerate(WORDS) if w["text"] == text and i not in removed][nth - 1:nth]
    if len(hits) != 1: sys.exit(f"REFUSING: clip word {text!r} occurrence {nth} not found")
    FALLBACK = True; t = gap_after(hits[0]); FALLBACK = False
    if t is None: t = quiet_after(hits[0]); QUIET_USED.append(text)
    cd = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=duration",
                               "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True).stdout)
    edits.append((t, "clip", (lead, path, cd, tail, gain, wpath, quoted)))
# a hold and a cut can share an edit point (v5: "resides." holds, then the traits section is cut); the hold must
# come first, or the concat restarts at the cut's start and puts the whole cut section back (seen: 187 s, not ~111).
edits.sort(key=lambda e: (e[0], e[1] == "cut"))
if DRY:
    print(f"take {TAKE}: {len(SILENCES)} pauses; {len(edits)} edit points; in quiet runs (no 0.2 s pause): {QUIET_USED}")
    sys.exit(0)

filt, parts, last, inputs = [f"anullsrc=r=48000:cl=mono,atrim=0:{LEAD}[lead]"], ["[lead]"], 0.0, ["-i", str(SRC)]
for k, (t, kind, v) in enumerate(edits):
    filt.append(f"[0:a]atrim={last}:{t},asetpts=PTS-STARTPTS[p{k}]"); parts.append(f"[p{k}]")
    if kind == "clip":
        lead, path, cd, tail, gain, _, _q = v; inputs += ["-i", str(path)]; j = len(inputs) // 2 - 1
        filt.append(f"anullsrc=r=48000:cl=mono,atrim=0:{lead}[l{k}]")
        filt.append(f"[{j}:a]aformat=sample_rates=48000:channel_layouts=mono,volume={gain}dB,asetpts=PTS-STARTPTS[c{k}]")
        filt.append(f"anullsrc=r=48000:cl=mono,atrim=0:{tail}[t{k}]")
        parts += [f"[l{k}]", f"[c{k}]", f"[t{k}]"]; last = t
    elif kind == "hold":
        filt.append(f"anullsrc=r=48000:cl=mono,atrim=0:{v}[s{k}]"); parts.append(f"[s{k}]"); last = t
    else:
        last = v
filt.append(f"[0:a]atrim={last},asetpts=PTS-STARTPTS[pe]"); parts.append("[pe]")
filt.append(f"{''.join(parts)}concat=n={len(parts)}:v=0:a=1,aresample=48000,"
            f"loudnorm=I=-16:TP=-1.5:LRA=11,apad=pad_dur={END_PAD}[out]")
subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filt),
                "-map", "[out]", "-ar", "48000", "-ac", "1", str(F / "audio/vo_voice.wav")], check=True)
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                            str(F / "audio/vo_voice.wav")], capture_output=True, text=True, check=True).stdout)

LEN = lambda kind, v: v if kind == "hold" else (v[0] + v[2] + v[3])
def shift(t):
    d = LEAD
    for c, kind, v in edits:
        if c < t: d += LEN(kind, v) if kind in ("hold", "clip") else -(v - c)
    return round(t + d, 3)
# scribe ends overrun into the pause, so a word can straddle its own hold; its end is the edit point, not the end
# of the inserted silence (v2 let such words run on through the hold, which put "after_phrase" anchors past the pause).
def end_at(w):
    inside = [c for c, kind, _ in edits if w["start"] < c < w["end"]]
    return min(inside) - 1e-6 if inside else w["end"]
al = {"_source": f"eee v1 take {TAKE} (eleven_v4, [thoughtfully] [calm], script v0.6 approved by shibboleth 2026-11-30 23:55Z), heard by scribe_v1 from the take "
                 f"fetched by URL; equal to audio/tts_text.txt (check_heard.py); build_vo.py led {LEAD} s and held {HOLDS}",
      "duration": round(dur, 2),
      "words": [{"word": w["text"], "start": shift(w["start"]), "end": shift(end_at(w))} for i, w in enumerate(WORDS) if i not in removed]}
# the clip's own words, at the clip's place: the line is captioned like the narration
for idx, (c, kind, v) in enumerate(edits):
    if kind != "clip": continue
    lead, path, cd, tail, gain, wpath, quoted = v
    # #9344: every edit BEFORE this one in the concat order, not only those at an earlier time. With "c2 < c", a hold
    # at the same pause as the clip (played first) was left out, which would place the clip's words a hold too early.
    d0 = LEAD + sum(LEN(k2, v2) if k2 in ("hold", "clip") else -(v2 - c2) for c2, k2, v2 in edits[:idx])
    base = c + d0 + lead
    cw = [{"word": w["text"], "start": round(base + w["start"], 3), "end": round(base + w["end"], 3)}
          for w in json.load(open(wpath))["words"]]
    if quoted: cw[0]["word"] = '"' + cw[0]["word"]; cw[-1]["word"] += '."'
    k = next(i for i, w in enumerate(al["words"]) if w["start"] > base)
    al["words"][k:k] = cw
    print(f"clip {path.name}: audio starts at {base:.3f} s, ends {base + cd:.3f} s")
al["words"].sort(key=lambda w: w["start"])
json.dump(al, open(F / "script/alignment.json", "w"), indent=1)
print("holds in quiet runs (no 0.2 s pause):", QUIET_USED)
print(f"vo_voice.wav {dur:.2f} s; {len(al['words'])} words; edits {[(round(c, 2), k) for c, k, _ in edits]}")
