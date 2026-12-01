"""Stage the v3 pictures and sound for the introduction film and add them to timeline/assets.json
(shibboleth 2026-12-01, 20:31Z to 21:13Z): the opening's coins sound, the U.S. Mint conveyor clip for "is a work that shows
what happens to money", the prism with the eye and the cent-sign cycle made by films/intro-2min/anim/.

    python3 -I films/intro-2min/timeline/stage_v3.py   (from the repo root; SL = the staged cents shortlist folder, ANIM = the rendered clips)
"""
import hashlib, json, os, pathlib, subprocess
ROOT = pathlib.Path(__file__).resolve().parents[3]
F = ROOT / "films/intro-2min"; OUT = ROOT / "public/assets/intro"
SL = pathlib.Path(os.environ.get("SL", "/mnt/user-data/uploads/cents shortlist"))
ANIM = pathlib.Path(os.environ.get("ANIM", "/tmp/claude-0/-home-user/30e12ac9-b8b3-5051-a8bd-c02a3a4895b6/scratchpad"))
J = json.load(open(F / "timeline/assets.json")); A = J["assets"]
sha1 = lambda p: hashlib.sha1(pathlib.Path(p).read_bytes()).hexdigest()
DATA = "Made for this film from the CENTS images (Rutherford Chang): films/intro-2min/anim/"
CLIPS = {
    # The clip carries a burned-in "Source: USMINT" credit at the lower left (y 1008-1044 of 1080). Cropped away here, since the
    # film shows no picture captions (shibboleth 2026-12-01); the U.S. Mint is named in the credits.
    "mint_belt": (SL / "penny production conveyor belt and funnel.mov", "crop=1320:1000:300:0",
                  "U.S. Mint penny production: cents pouring through a hopper, then along a conveyor belt", "U.S. Mint footage (public domain); from shibboleth's cents shortlist", "real"),
    "an_prism_eye": (ANIM / "pe5.mp4", None, "Cents in a horizontal line run into the eye at the centre of a triangle; seven separate bands of light leave it, "
                     "one word in each, red to violet: value, network, transformation, history, currency, systems, beauty (shibboleth's words)", DATA + "prism_eye3.py", "made"),
    "an_handoff": (ANIM / "handoff.mp4", None, "All 10,000 Cents grouped by wallet (cents.vision, 25 Oct 2026); the 58 whose wallet changed by 15 Nov "
                   "fly from the old holder to the new one", DATA + "anim.py handoff", "data"),
    "an_cent_cycle": (ANIM / "cent_cycle_v1.mp4", None, "The cent sign as a cycle: the c, with an arrowhead at each end, turns once around the fixed stroke",
                      DATA + "cent_cycle.py", "made"),
}
for k, (src, crop, subject, rights, kind) in CLIPS.items():
    dst = OUT / f"{k}.mp4"
    vf = ["-vf", crop] if crop else []
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-an", *vf, "-r", "30", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", str(dst)], check=True)
    p = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(dst)], capture_output=True, text=True).stdout)
    v = p["streams"][0]
    A[k] = {"path": f"public/assets/intro/{k}.mp4", "staged_as": f"intro/{k}.mp4", "sha1": sha1(dst), "bytes": dst.stat().st_size, "width": v["width"],
            "height": v["height"], "motion": True, "duration": round(float(p["format"]["duration"]), 3), "kind": kind, "subject": subject,
            "source": src.name, "rights": rights, "verified_at": "2026-12-01"}
# The opening's cent sign, melting under the title over the coins sound (shibboleth 2026-12-01 20:59Z: "have the cent symbol melting
# there over the course of that part"). melt.mp4's frames 0-55 slowed 2.2x with blended frames, so the sign is gone at about 3.9 s.
# Its last two frames (74, 75) flash part of the sign back, so they are cut; then the empty frame is held to 8 s.
dst = OUT / "melt_slow.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(OUT / "melt.mp4"), "-vf",
                "trim=end_frame=56,setpts=PTS*2.2,framerate=fps=30,tpad=stop_mode=clone:stop_duration=6", "-t", "8", "-an",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", str(dst)], check=True)
A["melt_slow"] = {**A["melt"], "path": "public/assets/intro/melt_slow.mp4", "staged_as": "intro/melt_slow.mp4", "sha1": sha1(dst),
                  "bytes": dst.stat().st_size, "duration": 8.0, "subject": "The cent sign melting, slowed to run under the title card (from melt.mp4)",
                  "verified_at": "2026-12-01"}
# The opening's sound (shibboleth: "put the uploaded audio with that, and start the voiceover after that").
src = pathlib.Path(os.environ.get("COINS", "/mnt/user-data/uploads/hearth/4d102e38-0985-4561-b08f-1f5c12bb86b3/4d102e38-0985-4561-b08f-1f5c12bb86b3.m4a"))
dst = F / "audio/beds/coins_falling.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-ac", "1", "-ar", "48000", str(dst)], check=True)
A["snd_coins_falling"] = {"path": str(dst.relative_to(ROOT)), "motion": False, "kind": "sound", "subject": "Coins falling (opening sound)",
                          "source": "coins falling hard start.m4a", "sha1": sha1(dst), "rights": "uploaded by shibboleth 2026-12-01 for this film; source to confirm",
                          "verified_at": "2026-12-01"}
json.dump(J, open(F / "timeline/assets.json", "w"), indent=1)
print(len(A), "assets")
