#!/usr/bin/env python3
"""Every figure the perilous Wall script states, measured on one dated snapshot.

    python3 films/wall-perilous/data/perilous.py --snapshot /mnt/project-files/collectors/snapshots/2026-12-15
    python3 films/wall-perilous/data/perilous.py --snapshot ... --control      # each control must go red

Refuses (exit 1) when a sentence of script v0.5 (voiceover.txt) is no longer supported. v0.3's
"forty-two" and "the only one" sentences were cut at the user's request (2026-12-15), so their
checks are gone too; the four controls still go red on what remains. Walls are built the way
collectors.html builds them (applyWalletGroups: a primary absorbs its secondaries, even when the
primary itself holds nothing). The artist wallet is never counted as a collector. No wallet
address is printed or written.
"""
import argparse, collections, copy, json, sys
from pathlib import Path

SKIP = {"unique_id", "year", "mint_mark", "id", "inscription_number", "rare_sats"}


def load(snap: Path):
    raw = snap / "raw"
    j = lambda n: json.load(open(raw / n))
    return dict(meta=j("merged-new2.json"), wi=j("wallet_index_cents.json"), groups=j("wallet-groups.json"),
                mk=j("mint_keeper.json"), dh=j("diamond_hands.json"), sc=j("set-counts.php"),
                rp=json.load(open(snap / "replay.json")), html=open(raw / "collectors.html").read())


def walls_of(d):
    wi, g = d["wi"], d["groups"]
    absorbed = {s for v in g.values() for s in v}
    out = {}
    for w in list(wi) + [p for p in g if p not in wi]:
        if w in absorbed: continue
        ids = list(wi.get(w, [])) + [n for s in g.get(w, []) for n in wi.get(s, [])]
        if ids: out[w] = sorted(ids)
    return out


def measure(d):
    meta, g = d["meta"], d["groups"]
    walls = walls_of(d)
    mk = lambda w: set(d["mk"].get(w, [])).union(*[set(d["mk"].get(s, [])) for s in g.get(w, [])])
    claimed = {r["wallet"]: r for r in d["rp"]["claimed"]}
    artist = [w for w, r in claimed.items() if r.get("featured_note")]
    collectors = [w for w in claimed if w not in artist]
    P = [w for w in collectors if claimed[w]["name"] == "perilous"]
    if len(P) != 1: sys.exit(f"REFUSING: {len(P)} claimed Walls named perilous")
    P = P[0]
    has = lambda c, t: any(c.get(f"{gr}_{t}") for gr in ("notable", "significant", "full"))
    trio = [n for n, c in meta.items() if "Speckles" in (c.get("contaminated") or []) and has(c, "obsidian") and has(c, "verdigris")]
    all_mk = [w for w in collectors if w in walls and mk(w) >= set(walls[w])]
    all_mk_any = [w for w in walls if mk(w) >= set(walls[w])]
    return {
        "total_walls": len(walls), "site_total": d["sc"]["totalCollectors"], "cents_total": sum(map(len, walls.values())),
        "collector_claims": len(collectors), "artist_walls": len(artist),
        "cents": walls[P], "years": sorted(meta[str(n)]["year"] for n in walls[P]),
        "minted_kept": sorted(mk(P)), "diamond_hands": bool(d["dh"].get(P)),
        "only_all_minted_claimed": [claimed[w]["name"] for w in all_mk],
        "all_minted_any_wall": len(all_mk_any),
        "signature": claimed[P]["signature"], "signature_source": claimed[P]["signature_source"],
        "c8305": {k: v for k, v in meta["8305"].items() if k not in SKIP | {"year", "mint_mark"}} | {"year": meta["8305"]["year"]},
        "trio_any_grade": len(trio), "trio_has_8305": "8305" in trio,
        "fingerprints": sum(1 for c in meta.values() if c.get("fingerprints")), "c6124_fp": bool(meta["6124"].get("fingerprints")),
        "c6124_year": meta["6124"]["year"],
        "c2429": (meta["2429"]["year"], meta["2429"]["mint_mark"], [k for k, v in meta["2429"].items() if k not in SKIP and v]),
        "badges": claimed[P]["rendered"],
        "speckles": sum(1 for c in meta.values() if "Speckles" in (c.get("contaminated") or [])),
        "contamination_types": sorted({t for c in meta.values() for t in (c.get("contaminated") or [])}),
        "no_trait": sum(1 for c in meta.values() if not any(v for k, v in c.items() if k not in SKIP)),
        "population": len(meta),
        # The grade comparison shown on screen.
        "c5147_obsidian": [gr for gr in ("notable", "significant", "full") if meta["5147"].get(f"{gr}_obsidian")],
        "c7823_obsidian": [gr for gr in ("notable", "significant", "full") if meta["7823"].get(f"{gr}_obsidian")],
        "pocket_rule": "if (count >= 5) return 'Nickel Club';\n      return 'Pocket Collection';" in d["html"],
        "dh_rule": "Held 1+ year with little to no selling" in d["html"],
    }


def check(m):
    errs = []
    want = lambda ok, msg: ok or errs.append(msg)
    want(m["total_walls"] == m["site_total"], f"floor: {m['total_walls']} Walls, the site counts {m['site_total']}")
    want(m["cents_total"] == 10000, "floor: the Walls do not hold exactly 10,000 Cents")
    want(m["cents"] == [2429, 6124, 8305], f"'three Cents': the Wall holds {m['cents']}")
    want(m["years"][0] == 1959 and m["years"][-1] == 1978, f"'from 1959 to 1978': {m['years']}")
    want(m["signature"] == 8305, "'Its signature Cent, number 8305'")
    want(set(m["minted_kept"]) == set(m["cents"]), "'minted all three ... still holds them'")
    want("Mint Keeper x 3" in m["badges"]["meta_badges"], "'All three carry the Mint Keeper badge' (card text)")
    b = m["badges"]
    want(len(b["trait_tags"]) == 4, f"'three Cents, carrying four traits between them': {b['trait_tags']}")
    want("Pocket Collection" in b["meta_badges"] and m["pocket_rule"], "'make the Wall a Pocket Collection, for one to four Cents'")
    want(m["dh_rule"], "'held its position for at least a year, with little to no selling' (the page's Diamond Hands text)")
    want(m["speckles"] == 95, f"'Ninety-five Cents carry Speckles': {m['speckles']}")
    want(len(m["contamination_types"]) == 12 and "Speckles" in m["contamination_types"], f"'one of the twelve types of contamination': {m['contamination_types']}")
    want(m["population"] == 10000 and 5000 < m["no_trait"] < 5500, f"'none of the nineteen traits, like just over half of all Cents': {m['no_trait']} of {m['population']}")
    want(m["c5147_obsidian"] == ["significant"] and m["c7823_obsidian"] == ["full"], f"on screen: #5147 significant, #7823 full obsidian: {m['c5147_obsidian']} {m['c7823_obsidian']}")
    want(m["diamond_hands"] and "Diamond Hands" in m["badges"]["meta_badges"], "'the Wall carries Diamond Hands'")
    c = m["c8305"]
    want(c.get("year") == 1959 and c.get("notable_obsidian") and c.get("notable_verdigris") and "Speckles" in (c.get("contaminated") or []),
         "'#8305 1959, notable obsidian, notable verdigris, Speckles'")
    want(m["trio_any_grade"] == 14 and m["trio_has_8305"], f"'Only fourteen ... Speckles, obsidian and verdigris together': {m['trio_any_grade']}")
    want(m["c6124_fp"] and m["c6124_year"] == 1978, "'#6124, from 1978, carries Fingerprints'")
    want(m["fingerprints"] == 224, f"'Two hundred and twenty-four Cents': {m['fingerprints']}")
    want(m["c2429"] == (1964, "D", []), f"'#2429, from 1964, D mint mark, none of the nineteen traits': {m['c2429']}")
    return errs


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--snapshot", type=Path, required=True); ap.add_argument("--control", action="store_true")
    a = ap.parse_args()
    d = load(a.snapshot)
    m = measure(d)
    errs = check(m)
    if not a.control:
        print(json.dumps({k: v for k, v in m.items() if k != "badges"}, indent=1, default=str))
        print(f"(also: {m['all_minted_any_wall']} of all {m['total_walls']} Walls hold only Cents they minted)")
        if errs: sys.exit("REFUSING:\n  " + "\n  ".join(errs))
        print("all script v0.5 figures hold on", a.snapshot.name); return
    if errs: sys.exit("controls need a passing snapshot first:\n  " + "\n  ".join(errs))
    # Controls: each perturbation must make check() refuse.
    def red(name, mutate):
        dd = copy.deepcopy(d); mutate(dd)
        e = check(measure(dd))
        print(("control red as it should be: " if e else "CONTROL FAILED to go red: ") + name + (f" -> {e[0]}" if e else ""))
        return bool(e)
    P = next(r["wallet"] for r in d["rp"]["claimed"] if r["name"] == "perilous")
    def sold(dd): dd["mk"][P] = [n for n in dd["mk"][P] if n != 2429]
    def rival(dd):
        w = next(r["wallet"] for r in dd["rp"]["claimed"] if r["name"] == "AK"); dd["mk"][w] = list(walls_of(dd)[w])
    def fp(dd): dd["meta"]["9999"]["fingerprints"] = not dd["meta"]["9999"].get("fingerprints")
    def lost_group(dd):   # the wall_focus bug: drop a primary that holds nothing itself
        p = next(p for p in dd["groups"] if p not in dd["wi"]); dd["wi"][p] = []
    def spk(dd): dd["meta"]["7313"]["contaminated"] = [t for t in dd["meta"]["7313"]["contaminated"] if t != "Speckles"]
    def trait2429(dd): dd["meta"]["2429"]["fingerprints"] = True
    ok = all([red("one Cent sold", sold), red("one Fingerprints Cent more", fp), red("one Speckles Cent less", spk),
              red("#2429 given a trait", trait2429)])
    # The floor control: rebuilding Walls without empty primaries must change the count.
    dd = copy.deepcopy(d); absorbed = {s for v in dd["groups"].values() for s in v}
    naive = {w for w in dd["wi"] if w not in absorbed}
    print(("control red as it should be: " if len(naive) != d["sc"]["totalCollectors"] else "CONTROL FAILED: ")
          + f"iterating wallet_index alone gives {len(naive)} Walls, the site {d['sc']['totalCollectors']}")
    if not ok: sys.exit(1)


if __name__ == "__main__":
    main()
