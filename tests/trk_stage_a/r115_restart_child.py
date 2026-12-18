"""R115 item 10: child side of the REAL OS-process restart over a DURABLE attempt-time file (SIM; CODER_AUTHORED_EXECUTION). `python -B -m tests.trk_stage_a.r115_restart_child cut|resume <k> <label> <dir>`. cut: runs the V6 feed to the label with a `FileBackend` time source in <dir>, fsyncs image / witness / parent store, prints the raw accepted records and the mints it made, then os._exit(0). resume: a FRESH interpreter reloads the bytes, reopens over the SAME time file, resumes, prints the independently-read accepted records, the mints it made and the result."""
import hashlib, json, os, pickle, sys
from tests.trk_stage_a import test_r112_recovery as R, r115_independent_chain as IC
from tests.trk_stage_a.test_r107_source import code
from stage_a.candidate_s3a import sim_attempt_time as ATM, sim_assembly as SA
from stage_a.errors import Refusal

def _fsync_write(path, obj):
    with open(path, "wb") as fh: fh.write(pickle.dumps(obj, protocol=4)); fh.flush(); os.fsync(fh.fileno())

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
        env = R.Env(k, time_backend=ATM.FileBackend(os.path.join(d, "time.json")))
        with env.active():
            if phase == "cut":
                f, sp, box = R.cut(k, env, label)
                _fsync_write(os.path.join(d, "box.pkl"), {"img": box["img"], "w": box["w"]}); _fsync_write(os.path.join(d, "store.pkl"), dict(env.store._d)); _fsync_write(os.path.join(d, "wit.pkl"), dict(env.time_witness._d))
                sys.stdout.write(json.dumps({"records": records(f.w), "mints": env.mints, "durable_last": env.time_backend.read(ATM.DurableAttemptTime.KEY)["last"]}) + "\n"); sys.stdout.flush(); os._exit(0)
            box = pickle.load(open(os.path.join(d, "box.pkl"), "rb")); env.store._d.clear(); env.store._d.update(pickle.load(open(os.path.join(d, "store.pkl"), "rb")))
            env.time_witness._d.clear(); env.time_witness._d.update(pickle.load(open(os.path.join(d, "wit.pkl"), "rb"))); st0, wt0 = dict(env.store._d), dict(env.time_witness._d)
            try: g = R.reopen(k, env, box, env.sp())
            except Refusal as e:      # R116: a source that cannot be proven is held at the reopen, before any effect (the typed code is reported, never swallowed)
                sys.stdout.write(json.dumps({"code": e.code, "status": None, "records": None, "mints": env.mints, "durable_last": None, "reopen_held": True, "store_same": dict(env.store._d) == st0, "witness_same": dict(env.time_witness._d) == wt0}) + "\n"); return
            c = code(R.resume, g, k)
            sys.stdout.write(json.dumps({"code": c, "status": g.read()["status"], "records": records(g.w), "mints": env.mints, "durable_last": env.time_backend.read(ATM.DurableAttemptTime.KEY)["last"], "reopen_held": False, "store_same": dict(env.store._d) == st0, "witness_same": dict(env.time_witness._d) == wt0}) + "\n")

if __name__ == "__main__": main(sys.argv[1:])
