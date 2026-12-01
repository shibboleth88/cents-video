"""Write timeline.json for the CENTS introduction film (script v0.6, approved by shibboleth 2026-11-30 23:55Z, "the voiceover script is good and we are ready to proceed"; first asked 2026-11-27: shibboleth asked for the film:
"Let's please make a video of the introduction of approximately 2.2 minutes"). Shots are anchored on phrases of
the recording (spoken forms, as in audio/tts_text.txt), so this file does not change when the take does. Every
picture named here must be in timeline/assets.json (stage_assets.py) or be a cents.vision front in public/hires/.

    python3 -I films/intro-2min/timeline/make_timeline.py   (from the repo root)
"""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[3]
F = ROOT / "films/intro-2min"
A = json.load(open(F / "timeline/assets.json"))["assets"]

def img(k):
    """An asset as the shot components take it: path under public/, and its size."""
    if k not in A: sys.exit(f"asset {k!r} is not in assets.json")
    a = A[k]
    return {"src": "assets/" + a["staged_as"], "w": a["width"], "h": a["height"]}
def clip(k):
    a = img(k); return {**a, "video": True}
def front(n):
    p = ROOT / f"public/hires/{n}.webp"
    if not p.exists(): sys.exit(f"front {n} is not in public/hires (stage_assets.py)")
    return f"hires/{n}.webp"

S = []
def shot(i, start, end, purpose, component, props, join=False):
    s = {"shot_id": i, "start": start, "end": end, "purpose": purpose, "visual_kind": "code", "component": component, "props": props}
    if join: s["join_prev"] = True
    S.append(s)
P = lambda t: {"at_phrase": t}
CAM_IN = {"from": {"k": 1.0, "x": 0.5, "y": 0.5}, "to": {"k": 1.1, "x": 0.5, "y": 0.5}}
CHANG = "Rutherford Chang"
TCI = "The Creative Independent, 2017"
STATEMENT = "Statement for CENTS"

# ---- 1. Chang's words about the penny
shot("s01_title", {"at_start": True}, P("I'm going to start"),
     "The web introduction's cent sign melts away and the title rises where it was. Not black at frame 0: the sign is there.",
     "IntroTitle", {"melt": "assets/" + A["melt"]["staged_as"], "titleAt": 66, "pre": "a brief introduction to"})
shot("s02_hoard", P("I'm going to start"), P("The penny, he said"),
     "Chang's line lit as he is quoted, over his studio desk of pennies (dimmed).",
     "IntroQuote", {"quote": {"at_phrase": "I'm going to start", "text": "I'm going to start hoarding pennies."}, "who": CHANG, "where": TCI,
                    "bg": {**img("desk"), "dim": 0.74, "from": {"k": 1.15, "x": 0.45, "y": 0.5}, "to": {"k": 1.0, "x": 0.5, "y": 0.5}}})
shot("s03_table", P("The penny, he said"), P("the lowest common"),
     "Copper cents on a table at the studio: the pennies he means.",
     "IntroPhoto", {**img("coins_table"), "label": "Copper cents at Chang's studio", **CAM_IN})
shot("s04_junk", P("the lowest common"), P("it's like nothing"),
     "'Junk': different Cents in succession behind his words.",
     "IntroFlash", {"fronts": [front(n) for n in [9344, 2616, 1511, 4273, 6129, 189, 1328, 9526, 478]], "every": 4, "who": CHANG,
                    "quote": {"at_phrase": "the lowest common", "text": "the lowest common denominator, it's like junk,"}}, join=True)
shot("s05_nothing", P("it's like nothing"), {"after_phrase": "it's like nothing.", "plus": 0.7},
     "A card with only his words 'it's like nothing' (shibboleth, 2026-11-27).",
     "IntroQuote", {"quote": {"at_phrase": "it's like nothing", "text": "it's like nothing."}, "size": 150, "maxLines": 2, "top": 720})
shot("s06_burst", {"after_phrase": "it's like nothing.", "plus": 0.7}, P("is a work that"),
     "Many Cents in quick succession (shibboleth), the work's name rising on 'CENTS'. 160 Cents drawn at random.",
     "IntroBurst", {"fronts": [f"assets/intro/burst/{n}.webp" for n in A["burst"]["cents"]], "every": 2,
                    "title": {"at_phrase": "What he made, CENTS", "text": "CENTS"}})

# ---- 2. What he made: medium and network
shot("s07_plaque", P("is a work that"), P("to a public network"),
     "Money as the state's record: Brenner's Lincoln, the face the cent carries.",
     "IntroPhoto", {**img("plaque"), "kicker": "Victor David Brenner", "label": "Lincoln plaque. Brenner designed the Lincoln cent of 1909",
                    "from": {"k": 1.0, "x": 0.5, "y": 0.42}, "to": {"k": 1.3, "x": 0.55, "y": 0.35}})
shot("s08_network", P("to a public network"), P("Ten thousand copper cents inscribed on Bitcoin"),
     "A drawing of the idea, not a map of real nodes: one holder of the record, then many.",
     "IntroNetwork", {"net_at": "a public network", "one": "A state authority",
                      "lines": [{"at_phrase": "a public network", "text": "A public network"},
                                {"at_phrase": "anyone can read", "text": "Anyone can read"},
                                {"at_phrase": "no one runs", "text": "No one runs"}]})
shot("s09_mosaic", P("Ten thousand copper cents inscribed on Bitcoin"), P("Released for next"),
     "All 10,000 Cents in number order, the camera pulling back from a few to all. The label says images, as the inscriptions are.",
     "IntroPhoto", {**img("mosaic"), "kicker": "10,000 images, inscribed on Bitcoin", "label": "Every Cent in CENTS, in number order",
                    "from": {"k": 5.0, "x": 0.5, "y": 0.5}, "to": {"k": 1.0, "x": 0.5, "y": 0.5}})
shot("s10_one_sat", P("Released for next"), P("the inscriptions moved"),
     "Released at one satoshi each. No dollar price.",
     "IntroFigure", {"items": [{"at_phrase": "Released for next", "big": "1 satoshi", "small": "each, at release"}]})
shot("s11_figure", P("the inscriptions moved"), P("set by the U.S. Treasury"),
     "A cent's value as a figure.",
     "IntroFigure", {"items": [{"at_phrase": "the inscriptions moved", "big": "1¢", "small": "a figure"}]})
shot("s11_treasury", P("set by the U.S. Treasury"), P("into an ongoing"),
     "The U.S. Treasury building while 'U.S. Treasury' is spoken (shibboleth 2026-12-01, the uploaded photograph).",
     "IntroPhoto", {**img("treasury"), "kicker": "The U.S. Treasury", "label": "Washington, D.C.", "from": {"k": 1.0, "x": 0.5, "y": 0.45}, "to": {"k": 1.12, "x": 0.5, "y": 0.4}})
shot("s11_cycle", P("into an ongoing"), P("set and set again"),
     "Arrows going round a circle in place of the words 'ongoing process' (shibboleth 2026-12-01). No text.",
     "IntroCycle", {})
shot("s12_people", P("set and set again"), P("It was born out"),
     "Keep, read, exchange (shibboleth 2026-12-01: the cents.vision screenshot, the traits image, the Bitcoin transactions diagram, "
     "and other possibilities; not ol1y). Keep: the 10,000 regrouping by wallet (data); read: cents.vision and the nineteen traits; "
     "exchange: Nakamoto's chain of transactions; each Cent: the nineteen traits.",
     "IntroSeq", {"items": [
         {**clip("an_keep"), "fit": "contain", "kicker": "Keep · 15 Nov 2026", "label": "10,000 Cents, grouped by their 2,089 wallets (cents.vision)"},
         {**img("vision_lab"), "at_phrase": "read and exchange", "kicker": "Read", "label": "cents.vision, the Traits Lab",
          "from": {"k": 1.0, "x": 0.5, "y": 0.2}, "to": {"k": 1.1, "x": 0.5, "y": 0.25}},
         {**img("whitepaper"), "fit": "contain", "at_phrase": "and exchange each", "kicker": "Exchange", "label": "Bitcoin's transactions: Nakamoto's paper of 2008, section 2"},
         {**img("traits19"), "fit": "contain", "at_phrase": "each Cent", "label": "The nineteen traits"}]})

# ---- 3. The hoarders, Chang's practice, the discrepancy
shot("s13_practice", P("It was born out"), P("A copper cent struck"),
     "Hoarding (penny rolls), the studio, then his body of work (shibboleth 2026-12-01): We Buy White Albums at UCCA and in the hand, "
     "with the White Albums composite under them; Class of 2008 for the systems, with Boom Propaganda heard in the pause after 'it.'.",
     "IntroSeq", {"items": [
         {**img("rolls"), "label": "Penny rolls at Chang's studio"},
         {**img("studio"), "at_phrase": "a strange kind of", "label": "Chang's studio"},
         {**clip("wa_zoom"), "at_phrase": "who had built a body", "kicker": "We Buy White Albums", "label": "UCCA Beijing, 2026. Sound: White Albums composite"},
         {**clip("wa_hands"), "at_phrase": "collecting as a practice", "kicker": "We Buy White Albums", "label": "Sound: White Albums composite, Side 1 x 100"},
         {**img("class2008"), "at_phrase": "and the systems that", "kicker": "Class of 2008", "label": "2008 to 2012, detail. Sound: Boom Propaganda",
          "from": {"k": 1.0, "x": 0.3, "y": 0.5}, "to": {"k": 1.25, "x": 0.62, "y": 0.4}}]})
shot("s14_1974", P("A copper cent struck"), P("holds more than"),
     "Copper cents, each from before 1983: four Cents dated 1974.",
     "IntroPhoto", {**img("one_year_1974"), "fit": "contain", "label": "Four Cents dated 1974", "from": {"k": 1.0, "x": 0.5, "y": 0.5}, "to": {"k": 1.5, "x": 0.38, "y": 0.5}})
shot("s15_stamp", P("holds more than"), P("Chang's statement for the work"),
     "More copper than a cent's worth: one design, many decades of Cents.",
     "IntroPhoto", {**img("one_stamp"), "fit": "contain", "label": "One design, struck across decades", **CAM_IN}, join=True)
shot("s16_statement", P("Chang's statement for the work"), P("He took ten thousand"),
     "The statement's own words on screen (Chang's), over every Cent dated 1971. The narration paraphrases them.",
     "IntroPhoto", {**img("struck_1971"), "fit": "contain", "kicker": "Chang's statement", "label": "“Recognizing these discrepancies in value…”",
                    "from": {"k": 1.0, "x": 0.5, "y": 0.5}, "to": {"k": 1.4, "x": 0.6, "y": 0.5}})

# ---- 4. Ten thousand, alike and unlike
shot("s17_desk", P("He took ten thousand"), P("Coins made to be identical"),
     "Out of circulation: pennies at the studio.",
     "IntroPhoto", {**img("desk"), "label": "Pennies at Chang's studio", "from": {"k": 1.25, "x": 0.5, "y": 0.6}, "to": {"k": 1.0, "x": 0.5, "y": 0.5}})
shot("s18_die", P("Coins made to be identical"), P("turned out to differ"),
     "Made to be identical: a die strikes every cent alike.",
     "IntroPhoto", {**img("die"), "label": "A die for the Lincoln cent, 2025", "kicker": "United States Mint", "from": {"k": 1.0, "x": 0.5, "y": 0.5}, "to": {"k": 1.25, "x": 0.52, "y": 0.42}})
CENTER = [0.3, 0.3, 0.7, 0.7]
shot("s19_three", P("turned out to differ"), P("These became ten thousand"),
     "Wear, toning, color, one Cent each as the word is said. Traits from the Trait Council's data (Sep 2026).",
     "IntroTriple", {"cents": [
         {"at_phrase": "turned out to differ", "front": front(4336), "n": 4336, "chip": "Wear", "trait": "Heavily Abraded", "box": CENTER},
         {"at_phrase": "toning and color", "front": front(1511), "n": 1511, "chip": "Toning", "trait": "Full Obsidian", "box": CENTER},
         {"at_phrase": "and color", "front": front(4273), "n": 4273, "chip": "Color", "trait": "Full Gold", "box": CENTER}]})

# ---- 5. What they became
shot("s20_inscriptions", P("These became ten thousand"), P("a melted mass"),
     "Ten thousand inscriptions: Cents in succession, others than the opening runs.",
     "IntroFlash", {"fronts": [front(n) for n in [1, 2, 3, 4, 5, 6, 7, 8820, 5553, 219, 1264, 9002, 6749, 8462, 1867, 10000, 1605, 3525, 9794]],
                    "every": 3, "label": "10,000 inscriptions on Bitcoin"})
shot("s21_pour", P("a melted mass"), P("in CENTS Block Copper"),
     "The melted copper: the outdoor pour, at its own resolution.",
     "IntroPhoto", {**img("pour"), "video": True, "fit": "contain", "kicker": "Casting CENTS Block Copper", "label": "The pour",
                    "from": {"k": 1.0, "x": 0.5, "y": 0.5}, "to": {"k": 1.0, "x": 0.5, "y": 0.5}})
shot("s22_block", P("in CENTS Block Copper"), P("a digital sculpture"),
     "CENTS Block Copper at UCCA, two visitors photographing it (shibboleth: no floor photo; the UCCA one with the two young women).",
     "IntroPhoto", {**img("ucca_photo"), "kicker": "CENTS Block Copper", "label": "UCCA Beijing, 2026",
                    "from": {"k": 1.15, "x": 0.5, "y": 0.55}, "to": {"k": 1.0, "x": 0.5, "y": 0.5}})
shot("s23_model", P("a digital sculpture"), P("as a full-block inscription"),
     "The block's digital model, turning.",
     "IntroPhoto", {**img("model"), "video": True, "fit": "contain", "kicker": "The block's digital model", "label": "A model of CENTS Block Copper",
                    "from": {"k": 1.0, "x": 0.5, "y": 0.5}, "to": {"k": 1.0, "x": 0.5, "y": 0.5}})
shot("s24_mempool", P("as a full-block inscription"), P("in CENTS Block eight three"),
     "The whole block of the chain that the inscription fills.",
     "IntroPhoto", {**img("mempool"), "fit": "contain", "kicker": "Bitcoin block 839,969", "label": "As mempool.space shows it",
                    "from": {"k": 1.0, "x": 0.5, "y": 0.5}, "to": {"k": 1.25, "x": 0.75, "y": 0.55}})
shot("s25_839969", P("in CENTS Block eight three"), P("and a living system"),
     "The name said over the model again (later in the clip): CENTS Block 839969 is the model, never the copper.",
     "IntroPhoto", {**img("model"), "video": True, "startFrom": 150, "fit": "contain", "kicker": "CENTS Block 839969", "label": "The model, inscribed on Bitcoin",
                    "from": {"k": 1.0, "x": 0.5, "y": 0.5}, "to": {"k": 1.12, "x": 0.5, "y": 0.5}})
shot("s26_system", P("and a living system"), P("Collectors offer readings"),
     "The living system (shibboleth 2026-12-01 asked for better imagery and options; this is the recommended one): all 10,000 Cents "
     "re-sorting, by year, by strongest patina, by wallet. The label follows the clip.",
     "IntroPhoto", {**clip("an_resort"), "fit": "contain", "from": {"k": 1.0, "x": 0.5, "y": 0.5}, "to": {"k": 1.0, "x": 0.5, "y": 0.5},
                    "steps": [{"f": 0, "kicker": "All 10,000 Cents", "text": "In number order"},
                              {"f": 22, "kicker": "By year", "text": "A column for each year, 1910 to 1982"},
                              {"f": 90, "kicker": "By patina", "text": "Each Cent by its strongest patina (Trait Council data)"},
                              {"f": 160, "kicker": "By wallet", "text": "2,089 wallets · cents.vision, 15 Nov 2026"}]})

# ---- 6. The collectors, carrying on
shot("s27_readings", P("Collectors offer readings"), P("cataloging every minute"),
     "Readings (no MAKES CENTS stills, shibboleth 2026-12-01): the Traits Atlas on cents.vision, its Verdigris page, the Trait Council's process.",
     "IntroSeq", {"items": [
         {**img("vision_atlas"), "label": "cents.vision, the Traits Atlas", "from": {"k": 1.0, "x": 0.5, "y": 0.2}, "to": {"k": 1.1, "x": 0.5, "y": 0.22}},
         {**img("vision_verdigris"), "at_phrase": "the collection's details", "label": "The Traits Atlas: Verdigris", "from": {"k": 1.0, "x": 0.5, "y": 0.35}, "to": {"k": 1.15, "x": 0.5, "y": 0.45}},
         {**img("trait_council"), "fit": "contain", "at_phrase": "and their significances", "label": "The Trait Council's process"}]})
shot("s28_mark", P("cataloging every minute"), P("trading and exchanging"),
     "Every minute mark: one Cent's catalog entry, its nine traits set one after another (Trait Council data, Sep 2026).",
     "IntroCatalog", {"front": front(9344), "n": 9344, "head": "1974",
                      "tags": ["Faceless", "Notable Gold", "Notable Abraded", "Corroded", "Orange", "Significant Obsidian",
                               "Significant Red", "Significant Verdigris", "Contaminated: Blood"]})
shot("s29_exchange", P("trading and exchanging"), P("forming a vibrant"),
     "Exchange, from the data: the Cents whose wallet changed in three weeks of cents.vision snapshots; then the Market.",
     "IntroSeq", {"items": [
         {**clip("an_moved"), "fit": "contain", "kicker": "Changed wallets", "label": "58 Cents, 25 Oct to 15 Nov 2026 · cents.vision"},
         {**img("vision_market"), "at_phrase": "continual transformation", "label": "cents.vision, the Lab Market",
          "from": {"k": 1.2, "x": 0.5, "y": 0.45}, "to": {"k": 1.0, "x": 0.5, "y": 0.4}}]})
shot("s30_community", P("forming a vibrant"), P("and carrying on"),
     "The community: collectors' Walls and the Sets on cents.vision (wallet addresses hidden in the capture).",
     "IntroSeq", {"items": [
         {**img("vision_collectors"), "label": "cents.vision, Collectors: claimed Walls", "from": {"k": 1.0, "x": 0.5, "y": 0.2}, "to": {"k": 1.0, "x": 0.5, "y": 0.45}},
         {**img("vision_sets"), "at_phrase": "around the work", "label": "cents.vision, the Sets", "from": {"k": 1.0, "x": 0.5, "y": 0.2}, "to": {"k": 1.1, "x": 0.5, "y": 0.25}}]})
shot("s31_carry", P("and carrying on"), {"after_phrase": "set in motion.", "plus": 1.0},
     "Carrying on: people around the work at UCCA. No closing on an ending.",
     "IntroPhoto", {**img("ucca_wide"), "label": "UCCA Beijing, 2026", "from": {"k": 1.0, "x": 0.5, "y": 0.5}, "to": {"k": 1.15, "x": 0.55, "y": 0.5}})
END = "set in motion."
shot("s32_end", {"after_phrase": END, "plus": 1.0}, {"after_phrase": END, "plus": 4.0}, "End card.",
     "IntroEnd", {"sites": ["cents.gallery", "cents.vision"]})
shot("s33_credits", {"after_phrase": END, "plus": 4.0}, {"at_end": True}, "Credits.",
     "Credits", {"lines": ["Words: Rutherford Chang, The Creative Independent, 2017, and his statement for CENTS",
                           "Works by Rutherford Chang: We Buy White Albums · Class of 2008 · Boom Propaganda · White Albums composite",
                           "Images: Rutherford Chang; cents.gallery media library; cents.vision; UCCA Beijing installation views",
                           "Animations from CENTS images and cents.vision data · mempool.space · Princeton University Art Museum · U.S. Mint (public domain)"],
                 "url": "cents.gallery"})

tl = {"essay": {"title": "CENTS", "subtitle": "An introduction", "author": "shibboleth",
                "source": "/mnt/project-files/intro-videos/intro-2min/intro_proposal_v0.5.md",
                "version": "v2 (2026-12-01): shibboleth's picture and sound notes of 2026-12-01 on v1; script v0.6, eee take 1"},
      "_what": "The CENTS introduction (about 1:58): Chang's penny lines, the medium and network, the copper hoarders and the UCCA survey, the discrepancy, ten thousand coins that differ, what they became, the collectors carrying on the gesture. Quotes from Chang only. A new picture about every 2-3 s.",
      "shots": S}
json.dump(tl, open(F / "timeline/timeline.json", "w"), indent=1, ensure_ascii=False)
print(len(S), "shots")
