"""Check what a take actually SAYS against the text it was asked to say.

Why this exists: `check_take.py` compares a scribe_v1 transcript of the TTS node
with the TTS text. On the ElevenLabs flows, scribe on a TTS node returns the
node's own prompt (the [thoughtfully] [calm] tags even come back as words), so
that comparison passes by construction (LEDGER: "A transcript identical to the
prompt is not evidence of what was said"). Here the take is fetched by URL into
a fresh asset that carries no prompt, so scribe has to recognise the audio. The
signs that it did: no tag tokens, numbers written as digits ("478", "10,000").

Both sides are normalised the same way: every run of number words becomes its
digits, read the way the voice reads them ("four seventy-eight" = 478,
"nineteen sixty-three" = 1963, "ten thousand" = 10000), and a few spellings of
the same sound are folded ("Dope Mind" = "Dopemind", "cents dot vision").

    python3 -I films/onecent-10000/audio/check_heard.py <heard_words.json> <tts_text.txt> [--control]

Copied for Cent #9344 from films/wall-dopemind/audio/check_heard.py (branch claude/project-thread-fiom8o).
Changes, each for a word this script says: "U C C A" (spelled so the voice reads the letters) is folded to
"ucca", which is how a recogniser writes it; British "catalogued"/"cataloguing" are folded to the American
spelling scribe writes; "beside cent" is accepted when heard as "besides cent" (the s of "cent" runs on
from "beside", so no recogniser can split them), and printed when it is. The alignment is written in the
words-file format build_vo.py reads ({"text", "type", "start", "end"}), and the direction tags are dropped
from the text before alignment.

Copied for Cent #8820 from films/onecent-9344/audio/check_heard.py. Changes: "hundred and" stays inside a
number run ("one hundred and eighty-three" = 183; from the #1328 copy); "Benyameen" (the voice text's
respelling of Benjamin, for the German pronunciation) is folded from what a recogniser writes, and each
such fold is printed; American "localized" and "gray" are folded to the script's British spellings.

Copied for Cent #10000 from films/onecent-8820/audio/check_heard.py. Change: "Rice" (the voice text's
respelling of Reiss, for its pronunciation) is folded from what a recogniser may write ("Reiss", "Reis",
"Rise"), and each such fold is printed.

Copied for Cent #1867 v1 from films/onecent-10000/audio/check_heard.py. Change: "cents.gallery" is folded
to "cents dot gallery", as "cents.vision" already was (the end card names both sites).

Copied for Cent #189 v1 from films/onecent-1867/audio/check_heard.py. Changes: "70%" as a recogniser writes it is read
"70 percent", as the text says it ("generally over about seventy percent"); British "catalogue" is folded to the
American "catalog" the script uses.

Copied for the introduction film from films/onecent-189/audio/check_heard.py. Change: "U.S." (written so the voice
says the letters) is folded to "us", which is how a recogniser writes it; a number read digit by digit ("eight three nine nine six nine")
becomes its digits (839969).

`--control` drops one word from the expected text and must fail.
"""
import json, re, sys

UNITS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen "
                                    "fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: 10 * i for i, w in enumerate("_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()) if w != "_"}
NUMWORDS = set(UNITS) | set(TENS) | {"hundred", "thousand"}
HOMOPHONES = {("where", "wear"), ("sense", "cents"), ("besides", "beside")}   # (heard, said); v3: "Cents" came back as "Sense"
ORDINALS = {"ninth": "9"}          # spoken ordinal -> the digits a recogniser writes ("9th" -> "9")
SPELLINGS = {"catalogue": "catalog", "catalogued": "cataloged", "cataloguing": "cataloging", "localized": "localised", "gray": "grey"}   # one sound, two spellings
NAME_FOLDS = {"benjamin": "benyameen", "benyamin": "benyameen", "benjamine": "benyameen", "benyamine": "benyameen",
              "reiss": "rice", "reis": "rice", "rise": "rice"}   # the respelled name, as heard; printed
FOLDS = [(("dope", "mind"), "dopemind"), (("u", "c", "c", "a"), "ucca")]  # several tokens, one word as heard


def groups_to_digits(ws):
    """A run of number words -> digits. With hundred/thousand, ordinary arithmetic;
    otherwise pair-reading: each 1-99 group contributes its digits in turn."""
    if "hundred" in ws or "thousand" in ws:
        total, cur = 0, 0
        for w in ws:
            if w in UNITS: cur += UNITS[w]
            elif w in TENS: cur += TENS[w]
            elif w == "hundred": cur *= 100
            elif w == "thousand": total += cur * 1000; cur = 0
        return str(total + cur)
    out, i = [], 0
    while i < len(ws):
        w = ws[i]
        if w in TENS and i + 1 < len(ws) and ws[i + 1] in UNITS and 0 < UNITS[ws[i + 1]] < 10:
            v = TENS[w] + UNITS[ws[i + 1]]; i += 2
        else:
            v = TENS.get(w, UNITS.get(w)); i += 1
        out.append(v)
    if len(out) == 1: return str(out[0])
    # Digit by digit ("eight three nine nine six nine" = 839969, the intro film): every group a single digit.
    if len(out) > 2 and all(v < 10 for v in out): return "".join(str(v) for v in out)
    return "".join(f"{v:02d}" if k else str(v) for k, v in enumerate(out))


def norm(text):
    t = text.lower()
    t = re.sub(r"\[[a-z ]+\]", " ", t)                    # direction tags, if any reached the text
    t = re.sub(r"(\d),(\d{3})", r"\1\2", t)               # 10,000 -> 10000
    t = re.sub(r"(\d)\s*%", r"\1 percent", t)                # 70% -> 70 percent (#189)
    t = t.replace("cents.vision", "cents dot vision").replace("cents.gallery", "cents dot gallery").replace("dope_mind", "dope mind").replace("dope mind", "dopemind")
    t = re.sub(r"\bu\.s\.", "us", t)                       # "U.S." as written for the voice, "US" as heard (intro film)
    t = re.sub(r"\b(\d+)(st|nd|rd|th)\b", r"\1", t)                  # 9th -> 9
    for w, d in ORDINALS.items(): t = re.sub(rf"\b{w}\b", d, t)        # ninth -> 9
    # Punctuation ends a number run ("nineteen seventy-nine, one of the three" is 1979 then 1),
    # and is then dropped, so it never has to agree between the two sides.
    t = re.sub(r"[.,;:!?\"]", " | ", t.replace("-", " "))
    toks = [SPELLINGS.get(w, w) for w in re.sub(r"[^a-z0-9|]+", " ", t).split()]
    for w in toks:
        if w in NAME_FOLDS and w != NAME_FOLDS[w]: print(f"name fold: heard {w!r} for {NAME_FOLDS[w]!r}")
    toks = [NAME_FOLDS.get(w, w) for w in toks]
    toks = _fold([(w, None) for w in toks])
    toks = [w for w, _ in toks]
    out, run = [], []
    for w in toks + ["|"]:
        if w in NUMWORDS or (w == "and" and run and run[-1] == "hundred"): run.append(w); continue
        if run: out.append(groups_to_digits(run)); run = []
        if w != "|": out.append(w)
    return out


def _fold(pairs):
    """Fold runs like ("u","c","c","a") into one token; each item is (token, source ids or None)."""
    out, k = [], 0
    while k < len(pairs):
        for seq, word in FOLDS:
            if tuple(p[0] for p in pairs[k:k + len(seq)]) == seq:
                ids = None if pairs[k][1] is None else set().union(*(p[1] for p in pairs[k:k + len(seq)]))
                out.append((word, ids)); k += len(seq); break
        else:
            out.append(pairs[k]); k += 1
    return out


def main():
    heard = json.load(open(sys.argv[1]))["words"]
    heard = " ".join(w["text"] for w in heard if w.get("type", "word") == "word")
    if re.search(r"\[(thoughtfully|calm)\]", heard):
        sys.exit("INSTRUMENT: the transcript contains the direction tags, so it is the prompt, not the audio")
    a, b = norm(heard), norm(open(sys.argv[2]).read())
    if "--control" in sys.argv: del b[len(b) // 2]
    # Words that sound the same cannot be told apart by any recogniser. Each accepted pair is
    # printed, never passed silently. ("wear" in "time, wear, and accumulated human use" came
    # back as "where" on v2 take 1.)
    if len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            if x != y and (x, y) in HOMOPHONES:
                print(f"homophone accepted at token {i}: heard {x!r} for {y!r} ({' '.join(b[max(0,i-3):i+3])})"); a[i] = y
    if a != b:
        k = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        print(f"MISMATCH at token {k}: heard {a[max(0,k-4):k+4]} vs text {b[max(0,k-4):k+4]} ({len(a)} vs {len(b)} tokens)")
        sys.exit(0 if "--control" in sys.argv else 1)
    if "--control" in sys.argv: sys.exit("CONTROL PASSED, which it must not")
    print(f"heard = text: {len(a)} tokens equal")


if __name__ == "__main__" and "--write-alignment" not in sys.argv:
    main()


# ---- alignment from the recognised timings -------------------------------------------
# `--write-alignment <out.json> <duration>`: give each word of the TTS text the timing of
# the recognised words it was matched to. The two sides are normalised as above, keeping
# track of which original words made each normalised token; where one token spans several
# words (a number said as "four seventy-eight", heard as "478"), those words share the span
# in proportion to their length.

def _subtokens(word):
    t = word.lower()
    t = re.sub(r"\[[a-z ]+\]", " ", t)
    t = re.sub(r"\bu\.s\.", "us", t)
    t = re.sub(r"(\d),(\d{3})", r"\1\2", t).replace("cents.vision", "cents dot vision").replace("cents.gallery", "cents dot gallery").replace("dope_mind", "dope mind")
    t = re.sub(r"\b(\d+)(st|nd|rd|th)\b", r"\1", t)
    for w, d in ORDINALS.items(): t = re.sub(rf"\b{w}\b", d, t)
    t = re.sub(r"[.,;:!?\"]", " | ", t.replace("-", " "))
    return [NAME_FOLDS.get(SPELLINGS.get(w, w), SPELLINGS.get(w, w)) for w in re.sub(r"[^a-z0-9|]+", " ", t).split()]


def norm_tracked(words):
    subs = [(s, {i}) for i, w in enumerate(words) for s in _subtokens(w)]
    merged = _fold(subs)                   # "u c c a" -> "ucca", keeping all four words
    out, run, src = [], [], set()
    for s, ids in merged + [("|", set())]:
        if s in NUMWORDS or (s == "and" and run and run[-1] == "hundred"): run.append(s); src |= ids; continue
        if run: out.append((groups_to_digits(run), src)); run, src = [], set()
        if s != "|": out.append((s, ids))
    return out


def write_alignment(heard_words, tts_text, out_path, duration, source):
    tts = re.sub(r"\[[a-z ]+\]", " ", tts_text).split()
    A, B = norm_tracked([w["text"] for w in heard_words]), norm_tracked(tts)
    if len(A) != len(B): sys.exit(f"REFUSING: {len(A)} heard tokens vs {len(B)} text tokens")
    timing = {}
    for (ta, ha), (tb, wb) in zip(A, B):
        if ta != tb and (ta, tb) not in HOMOPHONES: sys.exit(f"REFUSING: heard {ta!r} vs text {tb!r}")
        s0, s1 = min(heard_words[h]["start"] for h in ha), max(heard_words[h]["end"] for h in ha)
        ws = sorted(wb)
        L = sum(len(tts[w]) for w in ws); t = s0
        for w in ws:
            d = (s1 - s0) * len(tts[w]) / L
            prev = timing.get(w)
            timing[w] = (min(prev[0], t), max(prev[1], t + d)) if prev else (t, t + d)
            t += d
    missing = [i for i in range(len(tts)) if i not in timing]
    if missing: sys.exit(f"REFUSING: no timing for words {[tts[i] for i in missing[:5]]}")
    words = [{"text": tts[i], "type": "word", "start": round(timing[i][0], 3), "end": round(timing[i][1], 3)}
             for i in range(len(tts))]
    for a, b in zip(words, words[1:]):
        if b["start"] < a["start"]: sys.exit(f"REFUSING: timing goes backwards at {b['text']!r}")
    json.dump({"_source": source, "words": words, "duration": duration}, open(out_path, "w"), indent=1)
    print(f"wrote {out_path}: {len(words)} words, duration {duration}")


if __name__ == "__main__" and "--write-alignment" in sys.argv:
    i = sys.argv.index("--write-alignment")
    hw = [w for w in json.load(open(sys.argv[1]))["words"] if w.get("type", "word") == "word"]
    write_alignment(hw, open(sys.argv[2]).read(), sys.argv[i + 1], float(sys.argv[i + 2]), sys.argv[i + 3])
