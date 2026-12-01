"""(Assumes a batch reveal puts inscription i<n> at output n, offset 0, as ord's separate-outputs mode does.)
Follow one Cent's inscribed satoshi from its reveal transaction to where it sits now, via mempool.space (ordinal theory:
sats leave a transaction in input order, first in, first out; the inscription is on the first sat of the reveal's output 0)."""
import json, sys, time, urllib.request
API = "https://mempool.space/api"
def get(path):
    for k in range(4):
        try:
            req = urllib.request.Request(API + path, headers={"User-Agent": "cents-film-research"})
            with urllib.request.urlopen(req, timeout=30) as r: return json.loads(r.read())
        except Exception as e:
            time.sleep(2 + 3 * k); err = e
    raise err
def trace(insc_id, max_hops=40):
    txid, n = insc_id.rsplit("i", 1); n = int(n); off = 0
    tx = get(f"/tx/{txid}"); vout = n if n < len(tx["vout"]) else 0   # batch reveals: inscription i<n> on output n
    hops = [{"txid": txid, "vout": vout, "offset": off, "height": tx["status"].get("block_height"),
                                       "time": tx["status"].get("block_time"), "kind": "reveal", "n_in": len(tx["vin"]), "n_out": len(tx["vout"])}]
    for _ in range(max_hops):
        time.sleep(0.6)
        sp = get(f"/tx/{txid}/outspend/{vout}")
        if not sp.get("spent"): break
        t2 = get(f"/tx/{sp['txid']}"); vin = sp["vin"]
        pos = sum(i["prevout"]["value"] for i in t2["vin"][:vin]) + off
        acc = 0; nv = None
        for j, o in enumerate(t2["vout"]):
            if acc + o["value"] > pos: nv, noff = j, pos - acc; break
            acc += o["value"]
        hop = {"txid": sp["txid"], "height": t2["status"].get("block_height"), "time": t2["status"].get("block_time"),
               "n_in": len(t2["vin"]), "n_out": len(t2["vout"]), "from_vin": vin}
        if nv is None: hop["kind"] = "to fees"; hops.append(hop); break
        hop.update(vout=nv, offset=noff, value=t2["vout"][nv]["value"]); hops.append(hop)
        txid, vout, off = sp["txid"], nv, noff
    return hops
if __name__ == "__main__":
    print(json.dumps(trace(sys.argv[1]), indent=1))
