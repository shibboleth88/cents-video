"""Writes timeline.json for the perilous Wall (Collector Wall, v1).

    python3 films/wall-perilous/timeline/make_timeline.py     (from the repo root)

Script v0.5, after the user's notes of 2026-12-15: no "only Mint Keeper Wall" point; go into the
traits of the three Cents; say how a Wall is claimed (signature on cents.vision/collectors, or a
request in the Numismatists Discord linked on cents.gallery).

Every figure on screen is checked by data/perilous.py on the 2026-12-15 cents.vision snapshot; the
pools (Speckles, Fingerprints, the fourteen) are data/pools.json from the same snapshot. Zoom boxes
are fractions of the 1050px cents.vision fronts, read on gridded crops. Screenshots: the Collectors
page replayed offline from the snapshot with wallet lines hidden and the claim form emptied (no name,
no wallet); the Traits Atlas pages live; the cents.gallery footer live, cropped so its copper prices
are out. No wallet address appears. No price appears. No picture captions (user, 2026-12-01): the
readouts name the trait or grade the narration is on, which is the rule's stated exception.
"""
import json, pathlib
F = pathlib.Path(__file__).resolve().parent
al = json.load(open(F.parent / "script/alignment.json"))
SCRATCH = al.get("_source", "").startswith("SCRATCH")
TOTAL = round(al["duration"] * 30)
POOLS = json.load(open(F.parent / "data/pools.json"))
W = T = "perilous"
SIG = 8305
CREDIT = "3D render: 3DCENTS by sinvalli"
CLIP = {"src": f"3dcents/{SIG}-360-30fps.mp4", "width": 1080, "height": 1920, "frames": 150,
        "coin": {"cx": 539.5, "cy": 959.5, "d": 776}, "credit": CREDIT, "credit_at_end": True}
assert len(POOLS["speckles"]) == 95 and len(POOLS["fingerprints"]) == 224 and len(POOLS["trio"]) == 14 and SIG in POOLS["trio"]

# Zoom boxes on the fronts (fractions of the 1050px image).
OBSIDIAN_8305 = [0.09, 0.36, 0.37, 0.64]   # LIBERTY, where the dark patina is deepest
VERDIGRIS_8305 = [0.33, 0.24, 0.50, 0.41]  # the green on Lincoln's head
SPECKLES_8305 = [0.58, 0.60, 0.84, 0.86]   # the particles in the lower right field
PRINT_6124 = [0.58, 0.26, 0.84, 0.52]      # the ridges in the right field
D_2429 = [0.62, 0.60, 0.80, 0.78]          # the D under the date
QUOTE = "Even in their damage, coins carry histories of sovereignty, territory, and value."   # F111, check_quotes FOUND 2026-12-15

def shot(i, a, b, comp, props, purpose):
    return {"shot_id": i, "start": {"at_start": True} if a is None else {"at_phrase": a},
            "end": b if isinstance(b, dict) else {"at_phrase": b},
            "purpose": purpose, "visual_kind": "code", "component": comp, "props": props}
board = lambda show, moves=None, **kw: dict({"wall": W, "show": show, "moves": moves or []}, **kw)
badge = lambda ph, b: {"at_phrase": ph, "target": {"badge": b}, "mark": True}
hires = lambda n: f"hires/{n}.webp"
stand = lambda n, readout, caption, **kw: dict({"title": T, "n": n, "readout": readout, "caption": caption, "src": hires(n)}, **kw)
grade = lambda n, g: {"title": "Grades", "n": n, "readout": g, "caption": "Obsidian", "src": hires(n),
                      "zooms": [{"at_phrase": {"Notable": "Notable means clearly", "Significant": "significant a major presence",
                                                "Full": "full the dominant surface"}[g], "box": None}]}
END = {"after_phrase": "linked on cents dot gallery", "plus": 1.0}

opener = {"variant": "showcase", "wall": W, "show": "all", "until_phrase": "Its signature Cent, number", "moves": [],
          "progress": {"total_frames": TOTAL},
          "clip": dict(CLIP, src=f"3dcents/{SIG}-360-30fps-alpha.webm", alpha=True),
          # The mosaic lights first; the four trait tags light in turn as "four traits" is said (3.52 s, frame ~100).
          "sweep": [{"rows": ["mosaic"], "stagger": 6, "hold": 16}, {"rows": ["tags"], "stagger": 7, "hold": 24, "from": 98}]}

shots = [
 shot("p00_open", None, "Its signature Cent, number", "WallOpener", opener,
      "Showcase opener: the card from frame 0, #8305 turning in its slot (3DCENTS, alpha); the three mosaic Cents light, then the four trait tags as they are counted."),
 shot("p01_sig", "Its signature Cent, number", "Notable means clearly", "WallStandout",
      dict(stand(SIG, "1959", "Notable Obsidian", subtitle="Signature: CENT #8305"),
           clip=dict(CLIP, sync=True, still={"src": hires(SIG), "at_phrase": "It carries a notable obsidian", "r": 0.41}),
           zooms=[{"at_phrase": "often deepest along the lettering", "box": OBSIDIAN_8305, "mark": True}]),
      "#8305 turning (continuing the opener's turn), settling to its obverse as the obsidian patina is named; then in to LIBERTY, where it is darkest."),
 shot("p02_notable", "Notable means clearly", "significant a major presence", "WallStandout", grade(SIG, "Notable"),
      "Grades, cut back and forth (user, 2026-11-26): #8305, notable obsidian, whole."),
 shot("p03_significant", "significant a major presence", "full the dominant surface", "WallStandout", grade(5147, "Significant"),
      "#5147 (1956), significant obsidian (perilous.py checks the grade)."),
 shot("p04_full", "full the dominant surface", "It also carries a notable verdigris", "WallStandout", grade(7823, "Full"),
      "#7823 (1982-D), full obsidian (perilous.py checks the grade)."),
 shot("p05_verdigris", "It also carries a notable verdigris", "And Speckles, small particles", "WallStandout",
      dict(stand(SIG, "1959", "Notable Verdigris"), zooms=[{"at_phrase": "the green of copper's oxidation", "box": [0.2, 0.1, 0.75, 0.6]},
                                                          {"at_phrase": "here on Lincoln's head", "box": VERDIGRIS_8305, "mark": True}]),
      "Back to #8305: toward the head, then onto the green spot on it."),
 shot("p06_speckles", "And Speckles, small particles", "one of the twelve types", "WallStandout",
      dict(stand(SIG, "1959", "Speckles"), zooms=[{"at_phrase": "small particles scattered across", "box": SPECKLES_8305, "mark": True}]),
      "#8305: the particles in the lower right field."),
 shot("p07_contaminated", "one of the twelve types", "Ninety-five Cents carry Speckles", "WallShot",
      {"src": "vision/atlas_contaminated_top.png", "width": 1080, "height": 1920,
       "moves": [{"box": [0, 120, 1080, 900]},
                 {"at_phrase": "foreign matter that adhered", "box": [0, 480, 1080, 900], "focus": [30, 590, 1050, 885]}]},
      "Traits Atlas, Contaminated (cents.vision, captured live): the summary says it - visible foreign material that adhered after minting."),
 shot("p08_filter", "Ninety-five Cents carry Speckles", "Its three Cents, from", "CentFilter",
      {"title": "Speckles", "pool": POOLS["speckles"],
       "steps": [{"at_phrase": "Ninety-five Cents carry Speckles", "readout": "95", "caption": "Cents carry Speckles"},
                 {"at_phrase": "Only fourteen also carry", "keep": POOLS["trio"], "regroup": True, "readout": "14",
                  "caption": "with obsidian and verdigris"}],
       "mark": {"n": SIG, "at_phrase": "also carry obsidian and verdigris"}},
      "All 95 Speckles Cents, filtered to the 14 that also carry obsidian and verdigris (any grade); #8305 ringed."),
 shot("p09_pocket", "Its three Cents, from", "Number sixty-one twenty-four", "WallBoard",
      board("card", [badge("from nineteen fifty-nine to", "Years 1959"), badge("make the Wall a Pocket", "Pocket Collection")]),
      "The card: Years 1959-1978, then Pocket Collection (collectors.html: under 5 Cents)."),
 shot("p10_6124", "Number sixty-one twenty-four", "The Traits Atlas sets", "WallStandout",
      dict(stand(6124, "1978", "Fingerprints"), zooms=[{"at_phrase": "carries Fingerprints, a touch", "box": PRINT_6124, "mark": True},
                                                       {"at_phrase": "or gathered residue along", "box": [0.62, 0.30, 0.80, 0.48]}]),
      "#6124: in to the print in the right field, then closer on its ridges."),
 shot("p11_atlas_fp", "The Traits Atlas sets", "Two hundred and twenty-four", "WallShot",
      {"src": "vision/atlas_fingerprint_top.png", "width": 1080, "height": 1920,
       "moves": [{"box": [0, 120, 1080, 900]},
                 {"at_phrase": "if one hesitates to see", "box": [0, 560, 1080, 900], "focus": [30, 740, 1050, 840]}]},
      "Traits Atlas, Fingerprint (cents.vision, captured live): the sentence quoted, lit as it is read."),
 shot("p12_fp_all", "Two hundred and twenty-four", "In the words of Finn", "CentField",
      {"title": "Fingerprints", "ns": POOLS["fingerprints"], "mark": 6124, "readout": "224", "caption": "Cents carry Fingerprints", "texture": True},
      "All 224 Fingerprints Cents; #6124 marked."),
 shot("p13_quote", "In the words of Finn", "Number twenty-four twenty-nine", "QuoteOver",
      {"title": T, "src": "media/perilous_three.jpg", "img_w": 1560, "img_h": 540,
       "quote": f"“{QUOTE}”", "attribution": "Finn Brunton, Digital Cash, 2019", "quote_at": "Even in their damage"},
      "Brunton (Digital Cash, Princeton UP 2019, p. 187; F111, FOUND by check_quotes.py) over the Wall's three Cents. A general line about coins; nothing about Chang's intent."),
 shot("p14_2429", "Number twenty-four twenty-nine", "As of December twenty", "WallStandout",
      dict(stand(2429, "1964-D", "None of the 19 traits"), zooms=[{"at_phrase": "carries a D mint mark", "box": D_2429, "mark": True},
                                                                {"at_phrase": "and none of the nineteen", "box": None}]),
      "#2429: the D under the date, then the whole Cent (5,306 of 10,000 carry none of the 19; perilous.py)."),
 shot("p15_mint_keeper", "As of December twenty", "and the Wall carries Diamond", "WallBoard",
      board("card", [badge("all three carry the Mint", "Mint Keeper")]),
      "Mint Keeper x 3 badge, lit."),
 shot("p16_diamond", "and the Wall carries Diamond", "Find all of the Collector", "WallBoard",
      board("card", [badge("carries Diamond Hands", "Diamond"), {"at_phrase": "with little to no selling", "target": {"card": True}}]),
      "Diamond Hands badge, lit; then the whole card."),
 shot("p17_collectors", "Find all of the Collector", "A holder can claim", "WallShot",
      {"src": "vision/collectors_head.png", "width": 2160, "height": 700,
       "moves": [{"box": [0, 0, 2160, 700]}, {"at_phrase": "under Collectors", "box": [20, 50, 470, 160], "mark": True}]},
      "cents.vision Collectors page (snapshot replay): the header, then the page title."),
 shot("p18_claim", "A holder can claim", "or by putting in", "WallShot",
      {"src": "vision/claim_dialog.png", "width": 1128, "height": 952,
       "moves": [{"box": [0, 0, 1128, 952]},
                 {"at_phrase": "which moves no funds", "box": [0, 0, 1128, 952], "focus": [30, 165, 1100, 290]}]},
      "The page's claim form (opened from a card's Claim wall button, every field emptied): its note that signing moves no funds, lit."),
 shot("p19_discord", "or by putting in", END, "WallShot",
      {"src": "vision/gallery_footer_socials.png", "width": 1400, "height": 440,
       "moves": [{"box": [700, 40, 1400, 330]}, {"at_phrase": "Numismatists Discord, linked", "box": [740, 120, 920, 188], "mark": True}]},
      "cents.gallery footer, Socials: the Discord link (copper prices cropped out)."),
 {"shot_id": "p20_credits", "start": END, "end": {"at_end": True},
  "purpose": "End credits.", "visual_kind": "code", "component": "Credits",
  "props": {"lines": ["Images: Rutherford Chang via cents.vision (site by Dr. Martin Lehnen)", CREDIT,
                      "Trait definitions and grades: Traits Atlas, CENTS Trait Council",
                      "Quote: Finn Brunton, Digital Cash (Princeton University Press, 2019)",
                      "Wall data: cents.vision, 15 Dec 2026",
                      "Screens: cents.vision (Collectors, Traits Atlas), cents.gallery"], "url": "cents.gallery"}},
]
tl = {"essay": {"title": "Collector Wall", "subtitle": T, "author": "shibboleth", "source": "https://cents.vision/collectors.html",
                "version": ("SCRATCH timing (no voice yet) - " if SCRATCH else "") + "v1 (2026-12-15), the traits of its three Cents, script v0.5"},
      "_what": "Collector Wall: perilous. Data as of 2026-12-15 (cents.vision snapshot). No wallet address appears.",
      "shots": shots}
json.dump(tl, open(F / "timeline.json", "w"), indent=1, ensure_ascii=False)
print(f"{len(shots)} shots, {TOTAL} frames" + ("  [SCRATCH alignment: layout only, never render this]" if SCRATCH else ""))
