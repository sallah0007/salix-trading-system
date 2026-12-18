"""R88 item 6 (SIM; CODER_AUTHORED_EXECUTION). R87 BASELINE (Manager reproduction, recorded before repair): mixing ONE role (issuer, derived, outcomes or audit) from the alternate run (10,1),(20,1) into the default images was rejected by the OLD witness, but after `compose`, a FRESH test witness and `open_replay` over the mixed images, `read()` and `resume` reported COMPLETE_VERIFIED with zero work (21 saved with FW 1106, or 993 saved with FW 32); the expected fields caught three roles but missed a foreign audit; removing the audit or changing one digest to b'0'*64 also passed `read(expected)`. FIX: the plan carries a per-stage SEAL over each role-owned artifact bound to the FULL identity; `read` recomputes every seal, re-derives the values from the PLAN's own steps, and checks the stored issuance against the stored finals; INCONSISTENT is a status distinct from INCOMPLETE and from CURRENT-USE denied; `resume` holds before any effect and `read` never repairs."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_open as O
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
ALT = (("P1", 10.0, 1.0, 8, 20), ("P2", 20.0, 1.0, 10, 21)); EQ = (("P1", 100.0, 13.0, 8, 20), ("P2", 989.0, 4.0, 10, 21))
def done(steps=None):
    f = F.Feed.new() if steps is None else F.Feed.new(steps); f.run(); return f
def open_mixed(images):
    """compose over detached copies of the mixed images, a FRESH test witness captured over them, then open_replay with that witness hash (the Manager's reproduction recipe)"""
    w = F.R.capture({n: F.R.inmemory_reader(F._mk(copy.deepcopy(img))) for n, img in images.items()}, witness_id="W-mixed", namespace=F.NS, expected_roles=F.ROLES, transitions=F.TRANS)
    return O.open_replay(copy.deepcopy(images), w, trusted_hash=w.witness_hash, latest_hash=w.witness_hash, expect_namespace=F.NS, compose=F.Feed.compose, readers_of=lambda x: x.readers(), expected_roles=F.ROLES).world
def code(f, *a):
    try: f(*a)
    except Refusal as e: return e.code
class Mixed(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.base, cls.alt, cls.eq = done(), done(ALT), done(EQ); cls.bi, cls.ai, cls.ei = cls.base.images(), cls.alt.images(), cls.eq.images()
    def test_1_clean_controls_are_complete_and_the_zero_work_resume_is_unchanged(self):
        for f in (self.base, self.alt, self.eq):
            g = open_mixed(f.images()); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED"); b = copy.deepcopy(g.images()); g.resume(g.w.auth.evidence()); self.assertEqual(g.images(), b)
    def test_2_each_single_role_mixed_from_the_alternate_run_is_inconsistent_never_complete_and_resume_holds_with_no_write(self):
        for role in ("issuer", "derived", "outcomes", "audit", "ledger"):
            m = copy.deepcopy(self.bi); m[role] = copy.deepcopy(self.ai[role]); self.assertNotEqual(m, self.bi, role)
            g = open_mixed(m); rd = g.read(); self.assertEqual(rd["status"], "INCONSISTENT", (role, rd)); self.assertTrue(any(p.startswith("SIM_FEED_CROSS_STORE") for p in rd["problems"]), role)
            b = copy.deepcopy(g.images()); self.assertTrue((code(g.resume, g.w.auth.evidence()) or "").startswith("SIM_FEED_STORES_INCONSISTENT_HELD"), role); self.assertEqual(g.images(), b, role)
    def test_3_the_exact_manager_pairs_are_named_21_saved_with_fw_1106_and_993_saved_with_fw_32(self):
        m = copy.deepcopy(self.bi); m["derived"] = copy.deepcopy(self.ai["derived"]); rd = open_mixed(m).read(); self.assertIn("SIM_FEED_CROSS_STORE_VALUE_DIFFERS_FROM_PLAN:recording", rd["problems"]); self.assertEqual((rd["fields"]["recorded"][0], rd["fields"]["finals"]["FW"]["value"]), (21.0, 1106.0))
        m = copy.deepcopy(self.ai); m["derived"] = copy.deepcopy(self.bi["derived"]); rd = open_mixed(m).read(); self.assertEqual((rd["status"], rd["fields"]["recorded"][0], rd["fields"]["finals"]["FW"]["value"]), ("INCONSISTENT", 993.0, 32.0))
    def test_4_equal_output_different_provenance_is_caught_where_the_values_agree(self):
        for role in ("audit", "derived", "issuer", "outcomes"):
            m = copy.deepcopy(self.bi); m[role] = copy.deepcopy(self.ei[role]); rd = open_mixed(m).read(); self.assertEqual(rd["status"], "INCONSISTENT", role)       # same 113/993/1106 values, different lineage
    def test_5_removing_an_audit_record_or_zeroing_one_digest_is_no_longer_complete_even_under_direct_read_expected(self):
        for mode in ("remove", "zero"):
            m = copy.deepcopy(self.bi); k = sorted(m["audit"])[0]
            if mode == "remove": del m["audit"][k]
            else: m["audit"][k] = b"0" * 64
            g = open_mixed(m); rep = self.base.report(); rd = g.read({"op": rep["op"], "recorded": rep["recorded"], "issuance": rep["issuance"], "finals": rep["finals_full"]}); self.assertNotEqual(rd["status"], "COMPLETE_VERIFIED", mode); self.assertTrue(any("audit" in p for p in rd["problems"]), (mode, rd["problems"]))
        for role in ("derived", "issuer"):
            m = copy.deepcopy(self.bi); m[role] = {}; self.assertEqual(open_mixed(m).read()["status"], "INCONSISTENT", role)      # a removed record whose stage was sealed
    def test_6_read_never_repairs_and_incomplete_inconsistent_and_current_use_denied_are_distinct(self):
        m = copy.deepcopy(self.bi); m["issuer"] = copy.deepcopy(self.ai["issuer"]); g = open_mixed(m); b = copy.deepcopy(g.images()); g.read(); self.assertEqual(g.images(), b)
        cut = [c for c in done_with_cuts().cuts if c[0] == "legFW_done"][0]; g2 = open_mixed(cut[2]); self.assertEqual(g2.read()["status"], "INCOMPLETE")
        g3 = open_mixed(self.bi); g3.w.auth.set_rights("DENIED", "d"); rd = g3.read(); self.assertEqual((rd["status"], rd["fields"]["current_use"]), ("COMPLETE_VERIFIED", ["SIM_EFFECT_RIGHTS_NOT_ALLOWED_HELD"]))
    def test_7_identity_is_canonical_json_so_delimiters_cannot_collide(self):
        a, b = FI("FW", "a|b", "c", "d"), FI("FW", "a", "b|c", "d")
        self.assertNotEqual(F._ident(a), F._ident(b)); self.assertEqual(len({F._ident(FI("FW", "m", "s", "w")), F._ident(FI("ML", "m", "s", "w")), F._ident(FI("FW", "m2", "s", "w"))}), 3)
        self.assertIn(self.base.w.o["B"][1].gateway.final_store.identity_of("FW", "fw-a").manifest_or_dataset_binding_id, F._ident(self.base.w.o["B"][1].gateway.final_store.identity_of("FW", "fw-a")))      # the manifest/dataset binding id is part of the identity
def done_with_cuts():
    f = F.Feed.new(); f.run(stages=f.cut); return f
if __name__ == "__main__": unittest.main()
