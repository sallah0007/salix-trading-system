"""R119 item 3 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False). Permanent WORKER-LEVEL regression for the R118 typed identity: fresh `tools/r104_xproc_worker.py publish-aug --joint` and `publish-conn --profile` processes over a SHARED durable sqlite store. After a clean publish, the stored FW+ML `prepared` record's `identity.event[0]` 60 -> 60.0 (an equal float), 61, a wrong symbol and a str time are written directly into the store; every fresh worker must then HOLD (status not VERIFIED), write nothing (store byte-identical to the tampered store, zero writes), and the recovery flag must not be read as eligibility. Restoring the exact clean bytes lets ONE retry verify with zero writes, and a further historical replay writes nothing. HONEST STATUS: this is a permanent REGRESSION CONTROL, not a reproduced defect. Run unchanged on 76d12096 it ALSO passes (the worker detects the edit through another binding of the stored bytes), and disabling the `_validate_prepared` identity check does not break it (see the harness NO_CREDIT note), so the typed guard is not independently proven at worker level; it IS proven at the cold-read level by `test_r118_typed_record`. The Manager's after_commit NTH=2/3 crash-point variants are NOT built here (INSUFFICIENT_EVIDENCE: not reproduced by this method)."""
import json, os, sqlite3, subprocess, sys, tempfile, unittest
W = ["-B", "tools/r104_xproc_worker.py"]
def run(mode, db, *flags):
    p = subprocess.run([sys.executable, *W, mode, db, *flags], capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=os.getcwd()), timeout=300)
    assert p.returncode == 0, p.stderr[-600:]
    return json.loads(p.stdout.strip().splitlines()[-1])
def kv(db):
    c = sqlite3.connect(db); try_ = dict(c.execute("select key,data from kv")); c.close(); return try_
def put(db, key, data):
    c = sqlite3.connect(db); c.execute("update kv set data=? where key=?", (data, key)); c.commit(); c.close()
MUT = {"event0_float": lambda e: [float(e[0])] + e[1:], "event0_61": lambda e: [61] + e[1:], "event0_str": lambda e: [str(e[0])] + e[1:], "wrong_symbol": lambda e: [e[0], "EURUSD"] + e[2:], "event0_bool_true_not_60": lambda e: [True] + e[1:]}
MODES = (("publish-aug", ("--joint",)), ("publish-conn", ("--profile",)))
class Worker(unittest.TestCase):
    def test_1_a_typed_identity_edit_is_held_with_zero_writes_in_both_worker_modes_and_the_restored_record_verifies_once(self):
        n = 0
        for mode, flags in MODES:
            d = tempfile.mkdtemp(); db = os.path.join(d, "s.db"); first = run(mode, db, *flags); self.assertEqual(first.get("code"), None, (mode, first))
            keys = kv(db); pk = [k for k in keys if k.endswith("/prepared")]; self.assertEqual(len(pk), 1, (mode, pk)); pk = pk[0]; clean = keys[pk]
            again = run(mode, db, *flags); eff0 = again["effects"]; self.assertEqual(eff0, first["effects"], "historical replay adds no effect")
            for name, f in MUT.items():
                rec = json.loads(clean); rec["identity"]["event"] = f(rec["identity"]["event"]); put(db, pk, json.dumps(rec, sort_keys=True).encode()); tampered = kv(db)
                got = run(mode, db, *flags); tag = (mode, name, got)
                self.assertNotEqual(got.get("status"), "VERIFIED", tag); self.assertEqual(kv(db), tampered, (tag, "no new durable effect, seal or record")); self.assertEqual(got["effects"], eff0, tag)
                put(db, pk, clean); n += 1
            back = run(mode, db, *flags); self.assertEqual((back.get("code"), back.get("effects")), (None, eff0), (mode, back)); self.assertEqual(kv(db), keys, (mode, "the restored clean store is byte-identical: nothing was written"))
        self.assertEqual(n, 10)
if __name__ == "__main__": unittest.main()
