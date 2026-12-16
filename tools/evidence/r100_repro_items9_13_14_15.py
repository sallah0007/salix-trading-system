"""R100 reproduction of items 9, 13, 14, 15 (run with PYTHONPATH=<tree>; SIM; CODER_AUTHORED_EXECUTION). Prints one line per probe; run on clean R99 for the BEFORE and on the R100 head for the AFTER."""
import sys, os, json, copy, threading, time, contextlib
sys.path[:0] = [os.getcwd(), os.path.join(os.getcwd(), "tests")]
import trk_stage_a.conftest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_ancestry as AN, sim_composite as K, sim_ml_standalone as S, sim_ml_composition as M, sim_numeric as N
from trk_stage_a.test_r98_integrated import mk
from trk_stage_a.test_r99_composite import fresh
from trk_stage_a.test_r98_composite import done
from trk_stage_a import test_r93_standalone as ST
def code(f, *a, **k):
    try: r = f(*a, **k); return "OK" if r is None or not hasattr(r, "blockers") else ("OK blockers=%s" % (r.blockers,))
    except Refusal as e: return e.code
    except Exception as e: return "RAISED " + type(e).__name__
# ---- item 9: a retry challenge whose return is ignored / that swallows every Exception
from stage_a.candidate_s3a.sim_incremental import RetrySafeIncremental as RSI
from trk_stage_a import test_r93_incremental as I93
isnan = lambda v: v is not None and v != v
class ProbeNone(RSI):
    def push(self, row):
        if any(isnan(v) for v in row.values()): return None
        return super().push(row)
class ProbeRaise(RSI):
    def push(self, row):
        if any(isnan(v) for v in row.values()): raise RuntimeError("unrelated")
        return super().push(row)
class ProbeAdvance(RSI):
    def push(self, row):
        if any(isnan(v) for v in row.values()):
            try: return super().push(row)
            finally: self._rows.append({k: 0.0 for k in row})
        return super().push(row)
keep = N.RetrySafeIncremental
for P in (ProbeNone, ProbeRaise, ProbeAdvance):
    N.RetrySafeIncremental = P
    try: r = N.check(I93.mk(), {"num": [9., 8., 6., 4.], "den": [3., 2., 3., 1.]}); print("9 %s -> status %s retry %s" % (P.__name__, r["status"], r.get("retry")))
    except Exception as e: print("9 %s raised %s" % (P.__name__, type(e).__name__))
N.RetrySafeIncremental = keep
# ---- item 13: a withdrawal completing between the last guard read and the durable put (standalone)
def thirteen():
    u = S.SimMlStandalone.new(); u.strict_integrated = True; g, _ = ST.anc(); p = AN.Pin(g.digest(), g.subject, g.versions, origin="CARRIED"); src = AN.AuthoritativeSource(g, p); real = u.st.put_if_absent; log = []
    def put(key, raw):
        t = threading.Thread(target=lambda: (src.drop(), log.append("withdraw_done"))); t.start(); t.join(2)
        log.append("worker_alive_during_put" if t.is_alive() else "worker_finished_before_put"); r = real(key, raw); log.append("put_done"); t.join(5); return r
    u.st.put_if_absent = put
    try: z = u.consume(ancestry=src.get); res = "writes=%s read=%s" % (z["writes"], u.read()["status"])
    except Refusal as e: res = e.code
    print("13a standalone withdrawal from another thread inside the put:", log, res)
thirteen()
# ---- item 14
f, c, L, v, s, e = mk(); c.strict_integrated = True; c.require_ancestry_when_strict = True
try: z = c.consume(readback=e._provider, accepted_upstream=c.learned_basis(), ancestry=lambda: s.get()); print("14a strict composition consumer, lambda over the source ->", "effects", c.effects(), "read", c.read()["status"])
except Refusal as x: print("14a held", x.code)
u = S.SimMlStandalone.new(); u.strict_integrated = True; g, _ = ST.anc(); p = AN.Pin(g.digest(), g.subject, g.versions, origin="CARRIED")
for name, anc in (("lambda", lambda: (g, p)), ("tuple", (g, p))):
    try: z = u.consume(ancestry=anc); print("14b strict standalone, %s -> writes %s read %s" % (name, z["writes"], u.read()["status"])); u = S.SimMlStandalone.new(); u.strict_integrated = True
    except Refusal as x: print("14b held", name, x.code)
f, c, L, v, s, e = mk(); k = K.Composite(f, c, L, v, s.get); k.run(); k.entry.anchor = None; print("14c entry.anchor=None -> current_use eligible:", k.current_use()["eligible"])
# ---- item 15
k, a, _ = done(); old = k.evidence._d[a.key]; rec = json.loads(old[0]); rec["label"] = "SOMETHING_ELSE"; k.evidence._d[a.key] = (json.dumps(rec, sort_keys=True).encode(), old[1])
try: na = k.seal(); print("15d label changed in the stored evidence -> a fresh anchor was minted:", na.digest != a.digest, "read(new) =", k.read(na)["status"], "| read(original pin) =", k.read(a)["status"])
except Refusal as x: print("15d held", x.code)
f, c, L, ver, src, k = fresh(); k._world(); k._preflight(); k.entry.run(); d = f.stores()["rows"]._d; hk = "SIMULATION/head/claims"; h = json.loads(d[hk][0]); h["seq"] += 1; h["hash"] = "1" * 64; d[hk] = (json.dumps(h).encode(), d[hk][1]); d["SIMULATION/journal/claims/%020d/%s" % (h["seq"], h["hash"])] = (b"not-a-journal", d[hk][1])
try: an = k.seal(); print("15a seal over a forged journal tail -> sealed; read =", k.read(an)["status"], "| chains recorded:", {ns: len(v["chain"]) for ns, v in json.loads(k.evidence.get(an.key)[0])["history"]["chains"]["rows"].items()}["claims"])
except Refusal as x: print("15a held", x.code)
f, c, L, ver, src, k = fresh(); d = f.stores()["rows"]._d; h = json.loads(d["SIMULATION/head/claims"][0]); h["seq"] += 1; h["hash"] = "1" * 64; d["SIMULATION/head/claims"] = (json.dumps(h).encode(), 0); d["SIMULATION/journal/claims/%020d/%s" % (h["seq"], h["hash"])] = (b"not-a-journal", 0)
print("15b forged journal tail BEFORE the run ->", code(k.run), "effects", c.effects())
