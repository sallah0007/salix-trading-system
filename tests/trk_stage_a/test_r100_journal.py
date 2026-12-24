"""R100 item 15 (S3; B15 B16 TR-08/11; SIM; CODER_AUTHORED_EXECUTION; NOT a durability or exactly-once claim).
FOUND on R99 (tools/evidence/r100_repro_before.txt 15a-15d): (a) `_split` DISCARDED the verification problems of the journals, so a seal over a corrupt journal recorded the corruption as history; (b) the journals were first verified at read, not BEFORE the effects; (c) the canonical BYTES of a journal record / head (exact field set, the writer's canonical encoding of the record and of its `body_json`) were not checked; (d) after `k.evidence._d[a.key]` had its `label` changed, `k.seal()` MINTED A FRESH ANCHOR over the changed bytes (`_verified_successor` did not compare the label or the record shape) and `k.read(new)` was COMPLETE_VERIFIED.
R100: the journals of every successor role are verified (canonical bytes, the full sequence from 1 to the head, epoch continuity, branch/beyond-head/missing orphans and gaps) BEFORE the first effect, at seal (a problem holds `JOURNAL_NOT_VERIFIED`; nothing is recorded), at read and in a cold process; an existing record is compared with the current chains as an EXACT recorded prefix (a rollback, gap, orphan or forged successor is a hold) BEFORE the effects of a replay; an existing record is kept only if its shape, label, facts, bound and static roles are identical, and the ORIGINAL external pin (`pin=` / the carried anchor) is compared, so a fresh anchor is never minted over changed evidence.
NAMED LIMITS: with NO external pin carried a pin-less re-seal cannot tell an attacker who rewrote every consistent field (the pin is the only independent witness; `pin=` is opt-in); a forged `SNAPSHOT_RESOLVED` record inside the legitimate reopen allowance of the Core role (one per reopen; the kind is OBSERVED from a legitimate reopen of this SIM world, not read from a governed source) is not content-verified; the journals are synthetic in-process objects."""
import copy, json, os, subprocess, sys, tempfile, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_composite as K, sim_journal_verify as JV
from .test_r98_ancestry import code
from .test_r99_composite import Chains, fresh, rows, stat
from .test_r98_composite import done
F = Chains("test_7_the_manager_forged_tail_and_every_chain_defect_are_never_complete_warm_or_cold_and_the_original_is_complete_again"); CASES = Chains.CASES
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def forge_valid_successor(k, role="rows", ns="claims"):
    """a record that is a VALID link (canonical bytes, correct hash, same epoch) appended at the head: only the recorded prefix can refuse it"""
    from tracker_component.journal_port import record_hash; from tracker_component.canonical import canonical_json; from stage_a.storage.byte_primitives import canonical_bytes
    d = k.f.stores()[role]._d; hk = "SIMULATION/head/" + ns; h = json.loads(d[hk][0]); seq = h["seq"] + 1; bj = canonical_json({"forged": True}); rh = record_hash(seq, h["hash"], "FORGED", bj)
    rec = {"seq": seq, "prev_hash": h["hash"], "kind": "FORGED", "body_json": bj, "record_hash": rh, "epoch": h["epoch"], "writer": "w"}; d["SIMULATION/journal/%s/%020d/%s" % (ns, seq, rh)] = (canonical_bytes(rec), "e"); h["seq"] = seq; h["hash"] = rh; d[hk] = (canonical_bytes(h), d[hk][1])
def unsealed():
    f, c, L, ver, src, k = fresh(); k._world(); return f, c, k
class Before(unittest.TestCase):
    def test_1_every_journal_defect_is_held_before_the_first_effect_with_zero_writes(self):
        for how in CASES:
            f, c, L, ver, src, k = fresh(); F.forge(k, how); before = copy.deepcopy(f.images())
            out = code(k.run); self.assertEqual(out, "SIM_COMPOSITE_JOURNAL_NOT_VERIFIED_HELD", (how, out)); self.assertEqual(c.effects(), (0, 0), how); a = f.images(); self.assertTrue(all(a[r] == before[r] for r in a), "no role changed: " + str(how))
    def test_2_a_seal_over_a_corrupt_journal_holds_and_records_nothing(self):
        for how in CASES:
            f, c, L, ver, src, k = fresh(); k._world(); k._preflight(); k.entry.run(); F.forge(k, how); out = code(k.seal)
            self.assertEqual(out, "SIM_COMPOSITE_JOURNAL_NOT_VERIFIED_HELD", (how, out)); self.assertEqual(list(k.evidence._d), [], "nothing is recorded: " + str(how))
    def test_3_the_canonical_bytes_of_a_head_and_a_record_are_part_of_the_evidence(self):
        k, a, _ = done(); d = k.f.stores()["rows"]._d
        for what in ("head_spacing", "record_extra_field", "record_spacing", "body_json_spacing"):
            kk = {x: v for x, v in d.items()}; hk = "SIMULATION/head/claims"; jk = max(x for x in d if x.startswith("SIMULATION/journal/claims/"))
            if what == "head_spacing": d[hk] = (json.dumps(json.loads(d[hk][0])).encode(), d[hk][1])
            elif what == "record_extra_field": r = json.loads(d[jk][0]); r["extra"] = 1; d[jk] = (json.dumps(r, sort_keys=True, separators=(",", ":")).encode(), d[jk][1])
            elif what == "record_spacing": d[jk] = (json.dumps(json.loads(d[jk][0])).encode(), d[jk][1])
            else:
                r = json.loads(d[jk][0]); r["body_json"] = json.dumps(json.loads(r["body_json"]), sort_keys=True, indent=1); d[jk] = (json.dumps(r, sort_keys=True, separators=(",", ":")).encode(), d[jk][1])
            P = JV.verify_image(k.f.images()["rows"])[1]; self.assertTrue(P, what); self.assertNotEqual(stat(k.read(a)), "COMPLETE_VERIFIED", what); d.clear(); d.update(kk); self.assertEqual(stat(k.read(a)), "COMPLETE_VERIFIED", "restored: " + what)
class Recorded(unittest.TestCase):
    def test_4_a_replay_after_the_seal_holds_every_defect_and_a_valid_looking_forged_successor_before_any_effect(self):
        for how in CASES + [("rows", "claims", "valid_successor"), ("core", "rv", "valid_successor")]:
            k, a, _ = done(); w0 = (k.c._writes, k.c.effects())
            if how[2] == "valid_successor": forge_valid_successor(k, how[0], how[1])
            else: F.forge(k, how)
            out = code(k.run); self.assertIn(out, ("SIM_COMPOSITE_JOURNAL_NOT_VERIFIED_HELD", "SIM_COMPOSITE_JOURNAL_NOT_THE_RECORDED_PREFIX_HELD"), (how, out)); self.assertEqual((k.c._writes, k.c.effects()), w0, how)
            if how[2] == "valid_successor": self.assertEqual(JV.verify_image(k.f.images()[how[0]])[1], [], "the forged successor is a VALID chain: only the recorded prefix refuses it"); self.assertNotEqual(stat(k.read(a)), "COMPLETE_VERIFIED", how)
    def test_5_a_legitimate_cold_reopen_still_replays_and_reseals_as_a_verified_successor(self):
        from .r91_world import cold
        k, a, src = done(); g2, c2 = cold(k.f); k2 = K.Composite(g2, c2, k.ledger, k.ver, src.get, evidence=k.evidence, pin=a); k2.run(); self.assertEqual(k2.seal().digest, a.digest); self.assertEqual(stat(k2.read(a)), "COMPLETE_VERIFIED")
class Evidence(unittest.TestCase):
    def test_6_a_changed_label_is_never_blessed_by_a_fresh_anchor_and_the_original_pin_is_compared(self):
        k, a, _ = done(); old = k.evidence._d[a.key]; rec = json.loads(old[0]); rec["label"] = "SOMETHING_ELSE"; k.evidence._d[a.key] = (json.dumps(rec, sort_keys=True).encode(), old[1])
        self.assertNotEqual(stat(k.read(a)), "COMPLETE_VERIFIED", "the carried anchor digest differs")
        self.assertEqual(code(k.seal), "SIM_COMPOSITE_REBIND_HELD", "without a pin the label / shape comparison already refuses the re-seal"); k.pin = a; self.assertEqual(code(k.seal), "SIM_COMPOSITE_EVIDENCE_DIFFERS_FROM_THE_ORIGINAL_PIN_HELD"); self.assertEqual(code(k.run), "SIM_COMPOSITE_EVIDENCE_DIFFERS_FROM_THE_ORIGINAL_PIN_HELD")
        k.evidence._d[a.key] = old; self.assertEqual(stat(k.read(a)), "COMPLETE_VERIFIED"); self.assertEqual(k.seal().digest, a.digest, "restored: the same anchor")
    def test_7_removal_control_with_the_r99_successor_rule_a_fresh_anchor_is_minted_but_it_no_longer_reads_complete(self):
        k, a, _ = done(); old = k.evidence._d[a.key]; rec = json.loads(old[0]); rec["label"] = "SOMETHING_ELSE"; k.evidence._d[a.key] = (json.dumps(rec, sort_keys=True).encode(), old[1])
        r99 = lambda self, got, rec: json.loads(got).get("facts") == rec["facts"]      # DELIBERATE BREAK: R99 compared the facts and roles but neither the label nor the shape
        keep = K.read_record.__globals__["LABEL"]; K.Composite._verified_successor, real = r99, K.Composite._verified_successor
        try: fresh_anchor = k.seal()
        finally: K.Composite._verified_successor = real
        self.assertNotEqual(fresh_anchor.digest, a.digest); r = k.read(fresh_anchor); self.assertEqual(r["status"], "INCONSISTENT"); self.assertIn("composite_evidence_label_differs", r["problems"])      # R100's read refuses the changed label even under the old successor rule
A_SCRIPT = r'''
import sys, json, tests.trk_stage_a.conftest
from tests.trk_stage_a.test_r98_composite import done
from stage_a.candidate_s3a import sim_composite as K
k, a, _ = done(); json.dump({"carried": K.carry(k.f, k.evidence, a)}, open(sys.argv[1], "w"))
print("PROCESS_A_SEALED", a.digest[:12])
'''
B_SCRIPT = r'''
import sys, json, tests.trk_stage_a.conftest
from stage_a.candidate_s3a import sim_composite as K, sim_feed as F, sim_learned as LN, sim_ml_composition as M
from tests.trk_stage_a.test_r100_journal import F as FORGER, forge_valid_successor
carried = json.load(open(sys.argv[1]))["carried"]; how = sys.argv[2].split(",") if len(sys.argv) > 2 and sys.argv[2] != "none" else None
if how:
    images = {r: {k: bytes.fromhex(v) for k, v in im.items()} for r, im in carried["images"].items()}; g = F.Feed.compose(images, LN.AnchorLedger.from_json(carried["anchors"]))
    class Box: pass
    k = Box(); k.f = g
    (forge_valid_successor if how[2] == "valid_successor" else FORGER.forge)(k, *([how[0], how[1]] if how[2] == "valid_successor" else [tuple(how)]))
    carried = dict(carried, images={r: {kk: v.hex() for kk, v in im.items()} for r, im in g.images().items()})
r = K.verify_cold(carried)
print("COLD", r["status"], ",".join(r["problems"])[:160])
'''
class Processes(unittest.TestCase):
    def _run(self, script, *args):
        env = {**os.environ, "PYTHONPATH": ROOT + os.pathsep + ROOT}; p = subprocess.run([sys.executable, "-B", "-c", script, *args], cwd=ROOT, env=env, capture_output=True, text=True, timeout=300)
        self.assertEqual(p.returncode, 0, p.stderr[-800:]); return p.stdout
    def test_8_a_separate_process_seals_and_other_separate_processes_verify_the_original_and_every_forged_copy(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "carried.json"); self.assertIn("PROCESS_A_SEALED", self._run(A_SCRIPT, path))
            self.assertTrue(self._run(B_SCRIPT, path, "none").startswith("COLD COMPLETE_VERIFIED"), "the original verifies in an independent process")
            for how in (("rows", "claims", "tail"), ("core", "rv", "gap"), ("rows", "claims", "rollback"), ("core", "rv", "branch"), ("rows", "claims", "valid_successor"), ("core", "rv", "valid_successor")):
                out = self._run(B_SCRIPT, path, ",".join(how)); self.assertFalse(out.startswith("COLD COMPLETE_VERIFIED"), (how, out)); self.assertIn("COLD INCONSISTENT", out, how)
if __name__ == "__main__": unittest.main()
