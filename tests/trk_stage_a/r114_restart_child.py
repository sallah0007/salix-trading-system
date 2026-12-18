"""R114 item 9: child side of the REAL OS-process restart repro (SIM; CODER_AUTHORED_EXECUTION). `python -B -m tests.trk_stage_a.r114_restart_child cut|resume <k> <label|-> <dir> [clear]`.
cut: builds the V6 feed, stops at the label, fsyncs the durable image / witness / parent store to <dir>, then os._exit(0) (no cleanup, no atexit).
resume: a FRESH interpreter reloads those bytes, optionally clears ONLY the parent store, reopens and resumes, and prints one JSON line of observations (hold code, status, image/store/ledger fingerprints before and after)."""
from stage_a.candidate_s3a import sim_attempt_time as ATM
import copy, hashlib, json, os, pickle, sys
from tests.trk_stage_a import test_r112_recovery as R
from tests.trk_stage_a.test_r107_source import code

def _fsync_write(path, obj):
    with open(path, "wb") as fh: fh.write(pickle.dumps(obj, protocol=4)); fh.flush(); os.fsync(fh.fileno())
def _fp(o): return hashlib.sha256(pickle.dumps(o, protocol=4)).hexdigest()[:16]

def main(argv):
    phase, k, label, d = argv[:4]; label = None if label == "-" else label; clear = "clear" in argv[4:]
    with R.legacy_off():
        env = R.Env(k, time_backend=ATM.FileBackend(os.path.join(d, "time.json")), time_witness=ATM.FileWitness(os.path.join(d, "witness")))      # R116: the durable source (state file + witness directory) outlives the process; a strict recovery needs both
        with env.active():
            if phase == "cut":
                f, sp, box = R.cut(k, env, label)
                _fsync_write(os.path.join(d, "box.pkl"), {"img": box["img"], "w": box["w"]}); _fsync_write(os.path.join(d, "store.pkl"), dict(env.store._d))
                sys.stdout.write(json.dumps({"cut": True, "parent_keys": sorted(env.store._d)}) + "\n"); sys.stdout.flush(); os._exit(0)
            box = pickle.load(open(os.path.join(d, "box.pkl"), "rb")); env.store._d.clear(); env.store._d.update(pickle.load(open(os.path.join(d, "store.pkl"), "rb")))
            if clear: env.store._d.clear()
            g = R.reopen(k, env, box, env.sp()); before = (_fp(g.images()), sorted(env.store._d))
            c = code(R.resume, g, k); after = (_fp(g.images()), sorted(env.store._d))
            sys.stdout.write(json.dumps({"code": c, "status": g.read()["status"], "images_unchanged": before[0] == after[0], "store_before": before[1], "store_after": after[1]}) + "\n")

if __name__ == "__main__": main(sys.argv[1:])
