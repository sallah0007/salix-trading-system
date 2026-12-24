"""R115 item 10: child side of the REAL OS-process restart over a DURABLE attempt-time file (SIM; CODER_AUTHORED_EXECUTION). `python -B -m tests.trk_stage_a.r115_restart_child cut|resume <k> <label> <dir>`. cut: runs the V6 feed to the label with a `FileBackend` time source in <dir>, fsyncs image / witness / parent store, prints the raw accepted records and the mints it made, then os._exit(0). resume: a FRESH interpreter reloads the bytes, reopens over the SAME time file, resumes, prints the independently-read accepted records, the mints it made and the result."""
import hashlib, json, os, pickle, sys
from tests.trk_stage_a import test_r112_recovery as R, r115_independent_chain as IC
from tests.trk_stage_a.test_r107_source import code
from stage_a.candidate_s3a import sim_attempt_time as ATM, sim_assembly as SA
from stage_a.errors import Refusal

def _fsync_write(path, obj):
    with open(path, "wb") as fh: fh.write(pickle.dumps(obj, protocol=4)); fh.flush(); os.fsync(fh.fileno())

def wsnap(d):
    """R117: the DURABLE witness directory as bytes (name -> content); the witness is never carried in the restart snapshot"""
    w = os.path.join(d, "witness"); return {n: open(os.path.join(w, n), "rb").read() for n in sorted(os.listdir(w))} if os.path.isdir(w) else {}

def records(w):
    out = []
    for step in (0, 1):
        try: t, ref, r, n = IC.facts(w.a.rig.journals, w.rows, SA.T, w.chain["B"][step][1].row_hash); out.append({"step": step, "time": t, "record_hash": r.record_hash, "epoch": json.loads(r.body_json)["sifp_fencing_epoch"], "transition_hash": ref.target_hash.hex()})
        except Refusal as e: out.append({"step": step, "absent": e.code})
        except (KeyError, IndexError): out.append({"step": step, "absent": "ROW_NOT_YET_BUILT"})      # the row does not exist yet at this label
    return out

def main(argv):
    phase, k, label, d = argv[:4]
    with R.legacy_off():
        env = R.Env(k, time_backend=ATM.FileBackend(os.path.join(d, "time.json")), time_witness=ATM.FileWitness(os.path.join(d, "witness")))      # R117: ONE durable witness, independent of the restart snapshot, for every real child open
        with env.active():
            if phase == "cut":
                f, sp, box = R.cut(k, env, label)
                _fsync_write(os.path.join(d, "box.pkl"), {"img": box["img"], "w": box["w"]}); _fsync_write(os.path.join(d, "store.pkl"), dict(env.store._d))
                sys.stdout.write(json.dumps({"records": records(f.w), "mints": env.mints, "durable_last": env.time_backend.read(ATM.DurableAttemptTime.KEY)["last"]}) + "\n"); sys.stdout.flush(); os._exit(0)
            box = pickle.load(open(os.path.join(d, "box.pkl"), "rb")); env.store._d.clear(); env.store._d.update(pickle.load(open(os.path.join(d, "store.pkl"), "rb")))
            st0, wt0 = dict(env.store._d), wsnap(d)
            if phase == "crashmint":      # R117: wrap the REAL DurableAttemptTime.mint and die immediately after it returns 22, BEFORE the append can record it
                om = ATM.DurableAttemptTime.mint
                def dying(self):
                    v = om(self)
                    if v == int(os.environ.get("R117_DIE_AFTER", "22")): os._exit(73)
                    return v
                ATM.DurableAttemptTime.mint = dying
            try: g = R.reopen(k, env, box, env.sp())
            except Refusal as e:      # R116: a source that cannot be proven is held at the reopen, before any effect (the typed code is reported, never swallowed)
                sys.stdout.write(json.dumps({"code": e.code, "status": None, "records": None, "mints": env.mints, "durable_last": None, "reopen_held": True, "store_same": dict(env.store._d) == st0, "witness_same": wsnap(d) == wt0}) + "\n"); return
            dmg = os.environ.get("R118_DAMAGE")      # R118 item 1: damage the durable creation marker AFTER the source was opened and verified (construction-only checks missed this)
            if dmg:
                cp = os.path.join(d, "witness", ATM.DurableAttemptTime.CREATED.encode().hex())
                if dmg == "remove_created": os.remove(cp)
                else:
                    b = json.loads(open(cp, "rb").read()); b["fence"] += 1; open(cp, "wb").write(json.dumps(b, sort_keys=True).encode())
                wt0 = wsnap(d)
            ad = os.environ.get("R119_DAMAGE_AFTER_MINT")      # R119 item 1: damage the marker AFTER the bound `_time.mint` returned and BEFORE the acceptance CAS
            if ad:
                tm = g.w.acc._time; orig_mint = tm.mint; cp2 = os.path.join(d, "witness", ATM.DurableAttemptTime.CREATED.encode().hex())
                def mint_then_damage():
                    n = orig_mint()
                    if ad == "remove_created": os.remove(cp2)
                    else:
                        b2 = json.loads(open(cp2, "rb").read()); b2["fence"] += 1; open(cp2, "wb").write(json.dumps(b2, sort_keys=True).encode())
                    return n
                tm.mint = mint_then_damage; wt0 = wsnap(d)
            cas = os.environ.get("R120_CAS_DAMAGE")      # R120 items 1/4: damage the durable marker INSIDE the acceptance CAS window (after the last verify, at the head `put_if_match`), then inject UnknownCommit BEFORE or AFTER the real conditional write
            if cas:
                from stage_a.errors import UnknownCommit
                fault = os.environ.get("R120_CAS_FAULT", "none"); cp3 = os.path.join(d, "witness", ATM.DurableAttemptTime.CREATED.encode().hex()); tm3 = g.w.acc._time; om3 = tm3.mint; flag = {"minted": False, "fired": False}
                def mint_flag():
                    n = om3(); flag["minted"] = True; return n
                tm3.mint = mint_flag; st3 = type(env.store); op = st3.put_if_match
                def cas_put(self_, key, data, etag):
                    if not flag["minted"] or flag["fired"]: return op(self_, key, data, etag)
                    flag["fired"] = True
                    if cas == "remove_created": os.remove(cp3)
                    else:
                        b3 = json.loads(open(cp3, "rb").read()); b3["fence"] += 1; open(cp3, "wb").write(json.dumps(b3, sort_keys=True).encode())
                    if fault == "before": raise UnknownCommit("R120 injected before the write")
                    res = op(self_, key, data, etag)
                    if fault == "after": raise UnknownCommit("R120 injected after the write")
                    return res
                st3.put_if_match = cas_put; wt0 = wsnap(d)
            c = code(R.resume, g, k)
            sys.stdout.write(json.dumps({"code": c, "status": g.read()["status"], "records": records(g.w), "mints": env.mints, "durable_last": env.time_backend.read(ATM.DurableAttemptTime.KEY)["last"], "reopen_held": False, "store_same": dict(env.store._d) == st0, "witness_same": wsnap(d) == wt0, "witness_keys": sorted(wsnap(d))}) + "\n")

if __name__ == "__main__": main(sys.argv[1:])
