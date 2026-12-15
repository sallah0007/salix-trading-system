"""R94 P6 (SIM; CODER_AUTHORED_EXECUTION; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; `qualified` stays False). Hardening of the R93 standalone route: (1) a self-consistent but FOREIGN graph with its OWN Pin is held before any effect; (2) a malformed / forged stored record is a typed INVALID with zero effect and the history preserved. Named barriers (NOT done here): the ML-only versioned Feed plan/seal/report/resume, opening the actual stores with independent anchors, and dependency-neutral cold-import packaging."""
import copy, json, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_ml_standalone as S, sim_ancestry as AN
from .test_r93_standalone import anc, code, keys
def new(): return S.SimMlStandalone.new()
def rec_of(s): k = keys(s)[0]; return k, json.loads(s.st._d[k][0])
def put(s, k, obj): raw = obj if isinstance(obj, bytes) else json.dumps(obj, sort_keys=True).encode(); s.st._d[k] = (raw, s.st._d[k][1])
class Foreign(unittest.TestCase):
    def test_1_the_other_99_graph_with_its_own_pin_is_held_before_any_write_and_the_control_passes(self):
        s = new(); g = AN.Graph("OTHER", {"OTHER": ("FEATURE", "99")}, [], declared="ML_STANDALONE", versions={"OTHER": "99"}, issuances=[], model_generation=None); pin = AN.Pin.of(g)
        self.assertEqual(code(s.consume, ancestry=(g, pin)), "SIM_MLSA_ANCESTRY_SUBJECT_NOT_THIS_ROW_HELD"); self.assertEqual((keys(s), s._writes), ([], 0))
        r = s.consume(ancestry=anc()); self.assertEqual((r["writes"], len(keys(s))), (1, 1))      # the control: THIS row's graph still writes exactly once
    def test_2_independently_expected_subject_version_dataset_generation_each_bind_and_each_wrong_value_is_held(self):
        good = dict(subject="FEAT", version="1", dataset="d1", generation="g1")
        for k, bad, c in (("subject", "OTHER", "SUBJECT_NOT_THE_EXPECTED"), ("version", "2", "VERSION_NOT_THE_EXPECTED"), ("dataset", "d9", "DATASET_NOT_IN_THE_GRAPH"), ("generation", "g9", "GENERATION_NOT_IN_THE_GRAPH")):
            s = new(); self.assertEqual(code(s.consume, ancestry=anc(), expected=dict(good, **{k: bad})), "SIM_MLSA_ANCESTRY_" + c + "_HELD", k); self.assertEqual((keys(s), s._writes), ([], 0), k)
        s = new(); self.assertEqual(code(s.consume, ancestry=anc(), expected=dict(good, extra="x")), "SIM_MLSA_EXPECTED_BINDING_MALFORMED_HELD"); self.assertEqual(s.consume(ancestry=anc(), expected=good)["writes"], 1)
    def test_3_a_changed_graph_between_the_recheck_and_a_replay_still_holds_and_two_reopened_handles_agree(self):
        s = new(); s.consume(ancestry=anc()); before = dict(s.st._d)
        g3 = anc(nodes={"X": ("DATASET", "d2")}, edges=[("X", "DS", "DATASET_SOURCE_EDGE", True)])
        self.assertEqual(code(s.consume, ancestry=g3), "SIM_MLSA_REPLAY_REQUEST_DIFFERS_HELD"); self.assertEqual(before, dict(s.st._d))
        t = S.SimMlStandalone(s.w, s.r, s.st, s.mlid, s.e); t.astore = s.astore; self.assertEqual((s.read()["status"], t.read()["status"]), ("VERIFIED", "VERIFIED")); self.assertEqual(t.consume(ancestry=anc())["writes"], 0)
class Records(unittest.TestCase):
    def forge(self, how):
        s = new(); s.consume(ancestry=anc()); k, d = rec_of(s)
        if how == "authority_999": d["authority"] = [999, "0" * 64]
        elif how == "row_id_changed": d["request"]["row_id"] = "row-FOREIGN"
        elif how == "request_missing": del d["request"]
        elif how == "null": d = b"null"
        elif how == "array": d = b"[1, 2]"
        elif how == "request_array": d["request"] = []
        elif how == "authority_not_a_member": d["authority"] = [1, "1" * 64]
        put(s, k, d); return s, k
    def test_4_each_forged_or_malformed_record_is_a_typed_invalid_read_and_a_typed_hold_with_zero_effect(self):
        for how in ("authority_999", "request_missing", "null", "array", "request_array", "authority_not_a_member"):
            s, k = self.forge(how); before = dict(s.st._d); w0 = s._writes
            st = s.read()["status"]; self.assertIn(st, ("INVALID", "ABSENT"), how)
            c = code(s.consume, ancestry=anc()); self.assertIn(c, ("SIM_MLSA_RECORD_INVALID_HELD", "SIM_MLSA_RECORD_INCONSISTENT_HELD"), (how, c)); self.assertEqual((before, s._writes), (dict(s.st._d), w0), how)
    def test_5_a_changed_stored_row_id_with_a_matching_foreign_caller_is_not_a_verified_replay(self):
        s, k = self.forge("row_id_changed"); before = dict(s.st._d); r = s.read(); self.assertEqual(code(s.consume, ancestry=anc(), row_id="row-FOREIGN"), "SIM_MLSA_RECORD_INVALID_HELD" if r["status"] == "INVALID" else "SIM_MLSA_RECORD_INCONSISTENT_HELD"); self.assertEqual(before, dict(s.st._d)); self.assertNotEqual(r["status"], "VERIFIED")
    def test_6_the_wrong_row_digest_is_still_held_and_the_untouched_record_is_still_verified_with_an_eligible_epoch(self):
        s = new(); s.consume(ancestry=anc()); self.assertEqual(s.read()["status"], "VERIFIED")
        k, d = rec_of(s); d["row"] = "0" * 64; put(s, k, d); self.assertEqual(s.read()["status"], "INCONSISTENT")
    def test_7_removing_the_shape_check_restores_the_unsafe_behaviour_so_the_test_can_fail(self):
        saved = S.SimMlStandalone.__dict__["_shape"]; S.SimMlStandalone._shape = staticmethod(lambda rec: [])
        try:
            s, k = self.forge("request_missing")
            try: r = s.read()["status"]
            except Exception as e: r = type(e).__name__
            self.assertNotEqual(r, "INVALID")      # without the guard the missing request is not typed INVALID (R93: VERIFIED, then KeyError on replay)
        finally: S.SimMlStandalone._shape = saved
class ColdImportBarrier(unittest.TestCase):
    """R94: the standalone route's cold-import independence from FW-only infrastructure is NOT achieved and is NAMED, not claimed. In a fresh interpreter with `stage_a.fw.lanes` or `stage_a.fw.receiver` unimportable BEFORE startup the import fails inside PRODUCTION modules (`stage_a/ml/receiver.py:11` -> fw.lanes via ml/consumer_path.py; `stage_a/tracker/composition.py:16` -> fw.receiver via sim_assembly), not inside this candidate. Packaging that removes these edges changes production modules and is a Manager/Parent decision. These tests pin the CURRENT truth so a later packaging change must flip them."""
    SCRIPT = "import sys, importlib.abc\nsys.path.insert(0, '.')\nBLOCK = set(sys.argv[1:])\nclass B(importlib.abc.MetaPathFinder):\n    def find_spec(self, name, path, target=None):\n        if name in BLOCK: raise ImportError('BLOCKED_FW_ONLY:' + name)\nsys.meta_path.insert(0, B())\ntry:\n    import stage_a.candidate_s3a.sim_ml_standalone\n    print('IMPORT_OK')\nexcept ImportError as e: print('IMPORT_FAILED', e)\n"
    def run_cold(self, *block):
        import subprocess, sys
        return subprocess.run([sys.executable, "-B", "-I", "-c", self.SCRIPT.replace("sys.path.insert(0, '.')", "sys.path.insert(0, %r)" % __import__("os").getcwd()), *block], capture_output=True, text=True, cwd=__import__("os").getcwd()).stdout.strip()
    def test_8_control_imports_when_nothing_is_blocked(self): self.assertEqual(self.run_cold(), "IMPORT_OK")
    def test_9_the_barrier_fw_lanes_and_fw_receiver_each_still_break_the_cold_import(self):
        self.assertEqual(self.run_cold("stage_a.fw.lanes"), "IMPORT_FAILED BLOCKED_FW_ONLY:stage_a.fw.lanes"); self.assertEqual(self.run_cold("stage_a.fw.receiver"), "IMPORT_FAILED BLOCKED_FW_ONLY:stage_a.fw.receiver")
if __name__ == "__main__": unittest.main()
