"""R117 item 10 (01/02/12): the ATM.FileWitness is DURABLE and independent of the restart snapshot across every real SIM child open (SIM; CODER_AUTHORED_EXECUTION; `qualified` False). A child wraps the REAL `DurableAttemptTime.mint` and `os._exit(73)` immediately after it returns 22, before any append; only time.json is restored to 21; a fresh child must HOLD (the witness still has 22), never remint 22. Control: with the witness file for 22 removed (what the old in-memory `wit.pkl` snapshot amounted to) the same resume remints 22 and consumes. Parent verifies every child exit, result and effect."""
import json, os, subprocess, sys, tempfile, unittest
from stage_a.candidate_s3a import sim_attempt_time as ATM

HELD = "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD"
CUTS = [(k, lab) for k in ("fw", "ml") for lab in ("published0", "committed1")]

def child(*a, **env):
    p = subprocess.run([sys.executable, "-B", "-m", "tests.trk_stage_a.r115_restart_child", *a], capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=os.getcwd(), **env), timeout=300)
    return p.returncode, (json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else None), p.stderr[-500:]

def tfile(d): return os.path.join(d, "time.json")
def last(d): return json.load(open(tfile(d)))[ATM.DurableAttemptTime.KEY]["last"]
def wnames(d): return sorted(os.listdir(os.path.join(d, "witness")))
def setlast(d, v):
    j = json.load(open(tfile(d))); j[ATM.DurableAttemptTime.KEY]["last"] = v; json.dump(j, open(tfile(d), "w"))

def crashed(k, lab):
    """cut at <lab> (mint 21), then a NEW child resumes over the same dir and dies right after minting 22; returns (dir, time.json text at 21)"""
    d = tempfile.mkdtemp(); rc, c, err = child("cut", k, lab, d); assert rc == 0 and c["durable_last"] == 21, (rc, err)
    t21 = open(tfile(d)).read(); rc, out, err = child("crashmint", k, lab, d)
    assert rc == 73 and out is None, (k, lab, rc, err); assert last(d) == 22, last(d)
    return d, t21, c

class T(unittest.TestCase):
    def test_1_all_four_cuts_a_stale_time_file_with_the_durable_witness_is_held_before_any_change(self):
        for k, lab in CUTS:
            d, t21, c = crashed(k, lab); w0 = wnames(d); self.assertTrue(any(n for n in w0), (k, lab)); self.assertEqual(len(w0), 3, "state + created + minted/21 + minted/22 minus nothing: the 22 witness exists on disk")
            open(tfile(d), "w").write(t21); self.assertEqual(last(d), 21)      # ONLY time.json is restored
            rc, r, err = child("resume", k, lab, d); self.assertEqual(rc, 0, err)
            self.assertEqual((r["code"], r["reopen_held"], r["mints"], r["store_same"], r["witness_same"], r["status"]), (HELD, True, [], True, True, None), (k, lab))
            self.assertEqual(last(d), 21, "the held open did not advance the time file"); self.assertEqual(wnames(d), w0, "no witness added or removed")
    def test_2_control_without_the_durable_22_witness_the_same_resume_REMINTS_22(self):
        d, t21, c = crashed("fw", "published0"); os.remove(os.path.join(d, "witness", [n for n in wnames(d) if bytes.fromhex(n).decode().endswith("%020d" % 22)][0]))      # the in-memory snapshot witness never held 22
        open(tfile(d), "w").write(t21); rc, r, err = child("resume", "fw", "published0", d); self.assertEqual(rc, 0, err)
        self.assertEqual((r["code"], r["status"], r["mints"][:1]), (None, "COMPLETE_VERIFIED", [22]), "the old defect: 22 is minted a second time")
    def test_3_restoring_the_file_to_22_obtains_23_and_the_prior_accepted_row_is_identical(self):
        for k, lab in CUTS:
            d, t21, c = crashed(k, lab); rc, r, err = child("resume", k, lab, d); self.assertEqual(rc, 0, err)      # time.json is at 22
            self.assertEqual((r["code"], r["status"], r["mints"][0]), (None, "COMPLETE_VERIFIED", 23), (k, lab))
            pre = {x["step"]: x for x in c["records"] if "absent" not in x}; post = {x["step"]: x for x in r["records"]}
            for s, x in pre.items(): self.assertEqual(post[s], x, (k, lab, s))
            self.assertTrue(all(x["time"] in r["mints"] for s, x in post.items() if s not in pre), (k, lab, "every new row is stamped with its OWN fresh mint, never a reused time"))
    def test_4_missing_damaged_and_rolled_back_durable_state_is_held_with_no_effect(self):
        for k in ("fw", "ml"):
            for how in ("witness_dir_missing", "created_marker_emptied", "time_rollback_20", "time_missing"):
                d, t21, c = crashed(k, "published0"); w = os.path.join(d, "witness")
                if how == "witness_dir_missing":
                    import shutil; shutil.rmtree(w); setlast(d, 22)
                elif how == "created_marker_emptied":
                    open(os.path.join(w, [n for n in wnames(d) if bytes.fromhex(n).decode() == ATM.DurableAttemptTime.CREATED][0]), "wb").write(b"")
                elif how == "time_rollback_20": setlast(d, 20)
                else: os.remove(tfile(d))
                rc, r, err = child("resume", k, "published0", d); self.assertEqual(rc, 0, err)
                self.assertTrue(r["reopen_held"], (k, how, r)); self.assertEqual((r["mints"], r["store_same"]), ([], True), (k, how))
                self.assertEqual(r["code"], {"witness_dir_missing": HELD, "created_marker_emptied": "ATTEMPT_TIME_SOURCE_BINDING_DIFFERS_HELD", "time_rollback_20": HELD, "time_missing": HELD}[how], (k, how, r["code"]))
    def test_5_an_uncertain_second_commit_dies_after_23_and_a_restored_22_is_still_held(self):
        d, t21, c = crashed("fw", "published0"); rc, out, err = child("crashmint", "fw", "published0", d, R117_DIE_AFTER="23"); self.assertEqual((rc, out), (73, None), err); self.assertEqual(last(d), 23)
        open(tfile(d), "w").write(t21.replace('"last": 21', '"last": 22')); rc, r, err = child("resume", "fw", "published0", d); self.assertEqual(rc, 0, err)
        self.assertEqual((r["code"], r["mints"], r["store_same"], r["witness_same"]), (HELD, [], True, True)); self.assertEqual(last(d), 22)
        setlast(d, 23); rc, r, err = child("resume", "fw", "published0", d); self.assertEqual((rc, r["code"], r["status"], r["mints"][0]), (0, None, "COMPLETE_VERIFIED", 24), "the honest file resumes at 24: 22 and 23 stay burned")
if __name__ == "__main__": unittest.main()
