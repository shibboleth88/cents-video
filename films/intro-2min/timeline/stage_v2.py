"""Stage the v2 pictures and sound for the introduction film and add them to timeline/assets.json
(shibboleth 2026-12-01: White Albums clips, the Class of 2008 still, the U.S. Treasury photo, cents.vision pages,
the data animations made by films/intro-2min/anim/anim.py, and clips of Boom Propaganda and the White Albums composite).

    python3 -I films/intro-2min/timeline/stage_v2.py   (from the repo root; UP = the uploads folder, ANIM = the rendered clips)
"""
import hashlib, json, os, pathlib, subprocess, sys
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parents[3]
F = ROOT / "films/intro-2min"; OUT = ROOT / "public/assets/intro"
UP = pathlib.Path(os.environ.get("UP", "/mnt/user-data/uploads/hearth"))
ANIM = pathlib.Path(os.environ.get("ANIM", "/tmp/claude-0/-home-user/30e12ac9-b8b3-5051-a8bd-c02a3a4895b6/scratchpad/anim"))
VIS = pathlib.Path("/mnt/project-files/sets-video/vision-shots")
J = json.load(open(F / "timeline/assets.json")); A = J["assets"]
sha1 = lambda p: hashlib.sha1(pathlib.Path(p).read_bytes()).hexdigest()
def up(uuid):
    hits = list((UP / uuid).glob("*"))
    if len(hits) != 1: sys.exit(f"upload {uuid}: {len(hits)} files")
    return hits[0]
SHIB = "uploaded by shibboleth 2026-12-01 for this film"
STILLS = {
    "treasury": (up("9ed22baa-5ef2-4977-a50f-18acb48bf7b5"), "The U.S. Treasury building, Washington, D.C., with the statue of Albert Gallatin", SHIB + "; photographer to confirm"),
    "class2008": (up("7b5f202c-a0aa-4f03-b2fb-75a9d10f34ae"), "Rutherford Chang, Class of 2008 (2008-2012): newspaper portraits, grouped by name (detail)", "Rutherford Chang; " + SHIB),
    "vision_lab": (VIS / "01_home_lab_viewport.png", "cents.vision, Traits Lab: the Cents in number order (capture 24 Oct 2026)", "cents.vision (Dr. Martin Lehnen; cleared)"),
    "vision_market": (VIS / "01_home_market_viewport.png", "cents.vision, Lab Market: recently listed Cents (capture 24 Oct 2026)", "cents.vision (Dr. Martin Lehnen; cleared)"),
    "vision_atlas": (VIS / "02_trait_atlas_viewport.png", "cents.vision, Traits Atlas: codebook, minimums, exceptions (capture 24 Oct 2026)", "cents.vision (Dr. Martin Lehnen; cleared)"),
    "vision_verdigris": (VIS / "02_trait_atlas_verdigris_viewport.png", "cents.vision, Traits Atlas: Verdigris (capture 24 Oct 2026)", "cents.vision (Dr. Martin Lehnen; cleared)"),
    "vision_sets": (VIS / "03_sets_viewport.png", "cents.vision, Cents Sets (capture 24 Oct 2026)", "cents.vision (Dr. Martin Lehnen; cleared)"),
    "vision_collectors": (VIS / "04_collectors_claimed_scroll_03.png", "cents.vision, Collectors: claimed Walls, wallet addresses hidden (capture 24 Oct 2026)", "cents.vision (Dr. Martin Lehnen; cleared)"),
}
for k, (src, subject, rights) in STILLS.items():
    im = Image.open(src).convert("RGB"); im.thumbnail((1600, 1600)); dst = OUT / f"{k}.jpg"; im.save(dst, quality=90)
    A[k] = {"path": f"public/assets/intro/{k}.jpg", "staged_as": f"intro/{k}.jpg", "sha1": sha1(dst), "bytes": dst.stat().st_size, "width": im.width,
            "height": im.height, "motion": False, "kind": "real", "subject": subject, "source": src.name, "rights": rights, "verified_at": "2026-12-01"}
DATA = "Made for this film from the CENTS images (Rutherford Chang) and data: films/intro-2min/anim/anim.py"
CLIPS = {
    "wa_hands": (up("fadcdf56-2ba0-4b0b-b21b-5fb91a464e03"), "Rutherford Chang, We Buy White Albums: hands in gloves leafing through the albums", "Rutherford Chang; " + SHIB, "real"),
    "wa_zoom": (up("473ab12e-16a1-471e-b4de-d841eb2db824"), "Rutherford Chang, We Buy White Albums, at UCCA Beijing: the room, then a zoom into the album wall", "Rutherford Chang; " + SHIB, "real"),
    "an_keep": (ANIM / "keep2.mp4", "All 10,000 Cents in number order, regrouping by the wallet that holds each (cents.vision wallet index, 15 Nov 2026; 2,089 wallets); the camera starts close (Cents about 40 px) and pulls back", DATA, "data"),
    "an_moved": (ANIM / "moved.mp4", "The 58 Cents whose wallet changed between the cents.vision snapshots of 25 Oct and 15 Nov 2026, lit in the grid of all 10,000", DATA, "data"),
    "an_resort": (ANIM / "resort2.mp4", "All 10,000 Cents re-sorted: number order, by year (a column per year), by strongest patina (Trait Council data, Sep 2026), by wallet (15 Nov 2026)", DATA, "data"),
    "an_prism": (ANIM / "prism3.mp4", "A stream of Cents (32 px) through a drawn prism, fanning out by strongest patina (Trait Council data, Sep 2026)", DATA, "data"),
}
for k, (src, subject, rights, kind) in CLIPS.items():
    dst = OUT / f"{k}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-an", "-r", "30", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", str(dst)], check=True)
    p = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(dst)], capture_output=True, text=True).stdout)
    v = p["streams"][0]
    A[k] = {"path": f"public/assets/intro/{k}.mp4", "staged_as": f"intro/{k}.mp4", "sha1": sha1(dst), "bytes": dst.stat().st_size, "width": v["width"],
            "height": v["height"], "motion": True, "duration": round(float(p["format"]["duration"]), 3), "kind": kind, "subject": subject,
            "source": src.name, "rights": rights, "verified_at": "2026-12-01"}
# Sound (shibboleth: "use audio clips from the uploaded Boom Propaganda and White Albums composite album (from that one take a
# clip starting around 9:50)"). Cut long enough for their places; build_vo.py mixes them under and between the narration.
AU = F / "audio/beds"; AU.mkdir(exist_ok=True)
SOUND = {"wa_composite": (up("2f9d6c64-7306-478a-9f7d-60997fb885f1"), 590.0, 20.0, "Rutherford Chang, White Albums composite, Side 1 x 100, from 9:50"),
         "boom_propaganda": (up("481be3fc-db32-445b-8d13-e3762727d4ae"), 0.0, 20.0, "Rutherford Chang, Boom Propaganda, from 0:00")}
for k, (src, ss, dur, subject) in SOUND.items():
    dst = AU / f"{k}.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-t", str(dur), "-i", str(src), "-ac", "1", "-ar", "48000", str(dst)], check=True)
    A["snd_" + k] = {"path": str(dst.relative_to(ROOT)), "motion": False, "kind": "sound", "subject": subject, "source": src.name, "from_s": ss,
                     "seconds": dur, "sha1": sha1(dst), "rights": "Rutherford Chang; " + SHIB, "verified_at": "2026-12-01"}
json.dump(J, open(F / "timeline/assets.json", "w"), indent=1)
print(len(A), "assets")
