"""R120 item 3 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False). GENUINE FAILING CASES on 6f45bb4f (both Python versions the CI runs): `R104_CRASH_AT=after_commit R104_NTH=2 tools/r104_xproc_worker.py publish-aug --joint` / `publish-conn --profile` (exit 97), then ONE compact-JSON edit of the stored `prepared` record's `effects.issues[0]` (`manifest_hash` -> 64 ones, `generation_id` -> GEN-OTHER, `epoch_at_snapshot` 1 -> 1001, `request_start_ts` 60 -> 1060) with the crash flags unset: the fresh NTH=2 retry COMMITTED the altered record on BOTH paths (8 of 8). CAUSE: `SimFwMlConsume._effects_match` compared only the five keys of `_expected_effects` and the TYPE of the last two, so the historical issuance snapshot was never compared. NTH=3 (commit written): the run refused the altered record but the connected `current_use().eligible` stayed True for those four and for event 60->60.0, 61 and EURUSD (`SimIntegrated.report` never read the record's own validity). REPAIR: the expected effects recompute the historical issuance snapshot from the disposable registries the real consume uses; the report carries a `record` key. These are NOT regression-only controls: the two cuts fail on the old code; the clean and restored runs are the controls."""
import json, os, shutil, sqlite3, subprocess, sys, tempfile, unittest
W = ["-B", "tools/r104_xproc_worker.py"]
MODES = (("publish-aug", ("--joint",)), ("publish-conn", ("--profile",)))
def run(mode, db, flags, env=None):
    return subprocess.run([sys.executable, *W, mode, db, *flags], capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=os.getcwd(), **(env or {})), timeout=300)
def last(p): return json.loads(p.stdout.strip().splitlines()[-1])
def kv(db):
    c = sqlite3.connect(db); d = dict(c.execute("select key,data from kv")); c.close(); return d
def put(db, key, rec):
    c = sqlite3.connect(db); c.execute("update kv set data=? where key=?", (json.dumps(rec, sort_keys=True, separators=(",", ":")).encode(), key)); c.commit(); c.close()
def issue(k, v): return lambda r: r["effects"]["issues"][0].__setitem__(k, v)
def event(f): return lambda r: r["identity"].__setitem__("event", f(r["identity"]["event"]))
CUTS = {"manifest_hash": issue("manifest_hash", "1" * 64), "generation_id": issue("generation_id", "GEN-OTHER"), "epoch_at_snapshot": issue("epoch_at_snapshot", 1001), "request_start_ts": issue("request_start_ts", 1060)}
EVENT = {"event_float": event(lambda e: [float(e[0])] + e[1:]), "event_61": event(lambda e: [61] + e[1:]), "event_EURUSD": event(lambda e: [e[0], "EURUSD"] + e[2:])}
def crashed(mode, flags, nth):
    d = tempfile.mkdtemp(); db = os.path.join(d, "s.db"); p = run(mode, db, flags, {"R104_CRASH_AT": "after_commit", "R104_NTH": str(nth)}); assert p.returncode == 97, (mode, nth, p.returncode, p.stderr[-300:])
    pk = [k for k in kv(db) if k.endswith("/prepared")]; assert len(pk) == 1; return d, db, pk[0]
class Nth2(unittest.TestCase):
    def test_1_an_altered_issuance_snapshot_is_never_committed_by_the_retry_on_either_path(self):
        n = 0
        for mode, flags in MODES:
            d, db0, pk = crashed(mode, flags, 2); clean = json.loads(kv(db0)[pk])
            for name, f in CUTS.items():
                db = os.path.join(d, name + ".db"); shutil.copy(db0, db); rec = json.loads(json.dumps(clean)); f(rec); put(db, pk, rec); before = kv(db)
                p = run(mode, db, flags); got = last(p); tag = (mode, name, got.get("code"), got.get("status"))
                self.assertEqual(kv(db), before, (tag, "no new durable record")); self.assertNotEqual(got.get("status"), "VERIFIED", tag); self.assertTrue(got.get("code") is not None, tag); n += 1
        self.assertEqual(n, 8)
    def test_2_controls_the_unaltered_nth2_record_completes_and_a_restored_record_completes_once(self):
        for mode, flags in MODES:
            d, db0, pk = crashed(mode, flags, 2); clean = json.loads(kv(db0)[pk]); db = os.path.join(d, "r.db"); shutil.copy(db0, db)
            rec = json.loads(json.dumps(clean)); CUTS["epoch_at_snapshot"](rec); put(db, pk, rec); run(mode, db, flags); put(db, pk, clean)
            a = last(run(mode, db, flags)); self.assertIsNone(a.get("code"), (mode, a)); b = last(run(mode, db, flags)); self.assertEqual((b.get("code"), b.get("effects")), (None, a.get("effects")), (mode, b))
class Nth3(unittest.TestCase):
    def test_3_after_the_commit_an_altered_record_is_refused_with_no_write_no_seal_and_current_eligibility_false(self):
        n = 0
        for mode, flags in MODES:
            d, db0, pk = crashed(mode, flags, 3); clean = json.loads(kv(db0)[pk])
            for name, f in {**CUTS, **EVENT}.items():
                db = os.path.join(d, name + ".db"); shutil.copy(db0, db); rec = json.loads(json.dumps(clean)); f(rec); put(db, pk, rec); before = kv(db)
                got = last(run(mode, db, tuple(flags) + ("--report",))) if mode == "publish-conn" else last(run(mode, db, flags)); tag = (mode, name, got.get("code"), got.get("report"))
                self.assertEqual(kv(db), before, (tag, "no new durable record or seal"))
                if mode == "publish-conn": self.assertIs(got["report"]["eligible"], False, tag); self.assertEqual(got.get("seals"), 0, tag)
                else: self.assertNotEqual(got.get("status"), "VERIFIED", tag)
                n += 1
        self.assertEqual(n, 14)
    def test_4_control_a_clean_committed_record_stays_current_eligible_after_a_cold_restart(self):
        d, db0, pk = crashed("publish-conn", ("--profile",), 3); got = last(run("publish-conn", db0, ("--profile", "--report"))); self.assertIsNone(got.get("code"), got); self.assertIs(got["report"]["eligible"], True, got)
if __name__ == "__main__": unittest.main()
