"""R86 item 4 (SIM; CODER_AUTHORED_EXECUTION). Manager baseline (R85), reproduced on the R85 code BEFORE repair: two recorders sharing audit+derived stores, F=113 / G=993, distinct CALCULATE ids and ONE PERSIST id P: on the first audit put_if_absent the original function was restored and G ran to completion before F resumed -> both succeeded, TWO derived records, ONE audit; a raising audit put gave WRITE_FAILED with one derived and ZERO audits and a fresh retry returned 113 without repairing the audit and G then reused P; changing only the stored bits 113->995 made a retry of 113 return 995. Repaired semantics (SUPPLIED SIM semantics, no schedule adoption): every approval id is claimed FIRST in the durable audit store with the digest of its exact use (put_if_absent, atomic); the claim of the winner stands, a loser with other content is REUSED before any derived write; a claim without a derived record is completed by an exact same-content retry; a derived record without a claim (legacy/orphan) is repaired by an exact retry; the derived record carries a digest binding content, source, bits and wall and is verified before exposure; nothing is cleaned up by deleting history."""
import unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_recording as R
from stage_a.storage import object_store as OS
from . import test_r83_recording_policy as RP

code, ap = RP.code, RP.ap
class Hook(OS.InMemoryObjectStore):
    """a store whose put_if_absent can run a callback / raise BEFORE or AFTER storing"""
    def __init__(self): super().__init__(); self.before = None; self.after = None; self.puts = 0
    def put_if_absent(self, key, data):
        self.puts += 1
        if self.before: f, self.before = self.before, None; f(key)
        r = super().put_if_absent(key, data)
        if self.after: f, self.after = self.after, None; f(key)
        return r
def rec(derived, audit): return R.SimRecorder(lambda *a: "NEW", {RP.POL.ref: RP.POL}, lambda i, t, at: True, derived_store=derived, audit_store=audit)
def save(r, formula, value, calc, pers, t=10, **kw): return r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", formula, t, t, value, approvals=(ap("CALCULATE", t, calc, formula), ap("PERSIST_DERIVED", t, pers, formula)), **kw)
def n(store, prefix): return len([k for k in store._d if prefix in k])
class T(unittest.TestCase):
    def world(self): d, a = Hook(), Hook(); return d, a, rec(d, a), rec(d, a)
    def test_1_two_writers_one_persist_id_exactly_one_wins_in_both_orders_and_the_loser_leaves_nothing(self):
        for first in ("F", "G"):
            d, a, rf, rg = self.world(); res = {}
            plan = {"F": (rf, "F", 113.0, "CF"), "G": (rg, "G", 993.0, "CG")}; other = "G" if first == "F" else "F"
            def inner(key, other=other): res[other] = code(save, plan[other][0], plan[other][1], plan[other][2], plan[other][3], "P")
            a.before = inner                                                                                   # the OTHER writer runs to completion at the FIRST audit write of this one
            res[first] = code(save, plan[first][0], plan[first][1], plan[first][2], plan[first][3], "P")
            self.assertEqual(sorted(map(str, res.values())), ["None", "SIM_RECORDING_APPROVAL_ID_REUSED"], (first, res))   # exactly one wins
            self.assertEqual(n(d, "derived"), 1, first); self.assertEqual(res[other], None)                     # the writer that CLAIMED first (the inner one) owns the record
            self.assertEqual(n(a, "audit"), 2, first)                                           # the winner's PERSIST claim + its CALCULATE claim, and NOTHING from the loser
    def test_2_a_failed_claim_writes_no_derived_record_and_the_exact_retry_succeeds_then_the_id_stays_taken(self):
        d, a, rf, rg = self.world()
        def boom(key): raise OSError("down")
        a.before = boom; self.assertEqual(code(save, rf, "F", 113.0, "CF", "P"), "SIM_RECORDING_STORE_WRITE_FAILED_HELD")
        self.assertEqual((n(d, "derived"), n(a, "audit")), (0, 0))                                             # nothing exposed, nothing half-written
        self.assertEqual(save(rf, "F", 113.0, "CF", "P"), (113.0, 10)); self.assertEqual(code(save, rg, "G", 993.0, "CG", "P"), "SIM_RECORDING_APPROVAL_ID_REUSED"); self.assertEqual(n(d, "derived"), 1)
    def test_3_a_claim_without_a_derived_record_is_completed_by_the_exact_retry_and_blocks_other_content(self):
        d, a, rf, rg = self.world()
        def boom(key): raise OSError("down")
        d.before = boom; self.assertEqual(code(save, rf, "F", 113.0, "CF", "P"), "SIM_RECORDING_STORE_WRITE_FAILED_HELD"); self.assertEqual((n(d, "derived"), n(a, "audit") > 0), (0, True))      # the claim is durable, the record is not
        self.assertEqual(code(save, rg, "G", 993.0, "CG", "P"), "SIM_RECORDING_APPROVAL_ID_REUSED"); self.assertEqual(n(d, "derived"), 0)
        self.assertEqual(save(rf, "F", 113.0, "CF", "P"), (113.0, 10)); self.assertEqual(n(d, "derived"), 1)
    def test_4_a_derived_record_without_its_claim_is_repaired_by_the_exact_retry_without_a_second_effect(self):
        d, a, rf, rg = self.world(); save(rf, "F", 113.0, "CF", "P"); before = dict(d._d)
        for k in [k for k in a._d]: del a._d[k]                                                                 # SETUP ONLY: a legacy/orphan state (the R85 failure left exactly this)
        fresh = rec(d, a); self.assertEqual(save(fresh, "F", 113.0, "CF", "P"), (113.0, 10)); self.assertEqual(d._d, before); self.assertTrue(n(a, "audit") > 0)      # the claim is repaired, the record untouched
        self.assertEqual(code(save, rec(d, a), "G", 993.0, "CG", "P"), "SIM_RECORDING_APPROVAL_ID_REUSED")
    def test_5_corrupt_or_mismatched_stored_bits_are_never_exposed(self):
        import json
        d, a, rf, rg = self.world(); save(rf, "F", 113.0, "CF", "P"); k = next(k for k in d._d if "derived" in k); pristine = json.loads(d._d[k][0]); body = dict(pristine); orig = d._d[k]
        body["bits"] = "408f080000000000"; d._d[k] = (json.dumps(body, sort_keys=True).encode(), orig[1])         # ONLY the stored bits changed (113 -> 995)
        self.assertEqual(code(save, rec(d, a), "F", 113.0, "CF", "P"), "SIM_RECORDING_DERIVED_RECORD_MALFORMED_HELD"); self.assertEqual(code(save, rec(d, a), "F", 995.0, "CF2", "P2"), "SIM_RECORDING_DERIVED_RECORD_MALFORMED_HELD")
        d._d[k] = orig; self.assertEqual(save(rec(d, a), "F", 113.0, "CF", "P"), (113.0, 10))                    # restoration
        for bad in (b"not json", b"{}", json.dumps(dict(pristine, digest="0" * 64), sort_keys=True).encode(), json.dumps(dict(pristine, wall=11), sort_keys=True).encode()):
            d._d[k] = (bad, orig[1]); self.assertEqual(code(save, rec(d, a), "F", 113.0, "CF", "P"), "SIM_RECORDING_DERIVED_RECORD_MALFORMED_HELD", bad[:20])
        d._d[k] = orig
        ak = next(k for k in a._d if "audit" in k); a._d[ak] = (b"zz", a._d[ak][1]); self.assertEqual(code(save, rec(d, a), "F", 113.0, "CF", "P"), "SIM_RECORDING_APPROVAL_ID_REUSED")      # a corrupt claim never matches
    def test_6_lost_acknowledgement_on_the_claim_and_on_the_record_recovers_exactly(self):
        d, a, rf, rg = self.world(); a.after = lambda key: (_ for _ in ()).throw(OSError("ack lost")); self.assertEqual(code(save, rf, "F", 113.0, "CF", "P"), "SIM_RECORDING_STORE_WRITE_FAILED_HELD")
        self.assertEqual(save(rf, "F", 113.0, "CF", "P"), (113.0, 10))                                            # the claim was stored: the exact retry completes it
        d2, a2, r2, r3 = self.world(); d2.after = lambda key: (_ for _ in ()).throw(OSError("ack lost")); self.assertEqual(code(save, r2, "F", 113.0, "CF", "P"), "SIM_RECORDING_STORE_WRITE_FAILED_HELD")
        self.assertEqual(save(r3, "F", 113.0, "CF", "P"), (113.0, 10)); self.assertEqual(n(d2, "derived"), 1)
    def test_7_collisions_across_formulas_scopes_times_kinds_and_same_vs_different_values(self):
        d, a, rf, rg = self.world(); save(rf, "F", 113.0, "CF", "P")
        self.assertEqual(code(save, rg, "G", 993.0, "CG", "P"), "SIM_RECORDING_APPROVAL_ID_REUSED")                # other formula, same PERSIST id
        before = dict(a._d); self.assertEqual(code(save, rg, "G", 993.0, "CF", "PG"), "SIM_RECORDING_APPROVAL_ID_REUSED"); self.assertEqual(a._d, before)      # other formula, same CALCULATE id (a different grant): NO orphan PERSIST claim is left behind
        self.assertEqual(code(lambda: rg.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 11, 113.0, approvals=(ap("CALCULATE", 10, "CF", "F"), ap("PERSIST_DERIVED", 10, "P", "F")))), "SIM_RECORDING_APPROVAL_ID_REUSED")           # other wall time, same ids
        self.assertEqual(code(save, rg, "F", 114.0, "C2", "P2"), "SIM_RECORDING_DERIVED_CONFLICT_HELD")            # same key, different value, fresh ids
        self.assertEqual(save(rg, "F", 113.0, "C3", "P3"), (113.0, 10))                                           # same key, same value, fresh ids: the original
        self.assertEqual(code(lambda: rg.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "H", 10, 10, 1.0, approvals=(ap("CALCULATE", 10, "P", "H"), ap("PERSIST_DERIVED", 10, "PH", "H")))), "SIM_RECORDING_APPROVAL_ID_REUSED")   # a PERSIST id reused as a CALCULATE id
        self.assertEqual(n(d, "derived"), 1)
    def test_8_on_demand_calculation_leaves_no_history_and_a_formula_approval_never_records(self):
        d, a, rf, rg = self.world(); self.assertEqual(rf.calculate("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, lambda: 113.0, approvals=(ap("CALCULATE", 10, "CF", "F"),)), 113.0)
        self.assertEqual((len(d._d), len(a._d)), (0, 0)); self.assertEqual(code(rf.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 113.0, approvals=(ap("CALCULATE", 10, "CF", "F"),)), "SIM_RECORDING_PERSIST_NOT_APPROVED")
        self.assertEqual((len(d._d), len(a._d)), (0, 0))
    def test_9_a_fresh_service_over_the_same_stores_keeps_every_claim_and_raw_backfill_ids_are_durable_too(self):
        d, a, rf, rg = self.world(); save(rf, "F", 113.0, "CF", "P"); fresh = rec(d, a); self.assertEqual(code(save, fresh, "G", 993.0, "CG", "P"), "SIM_RECORDING_APPROVAL_ID_REUSED")
        bf = lambda r, bar, i: r.backfill("POLICY-SIM-1", 1, "XAUUSD", "H1", bar, 10, 22, ap("BACKFILL", 10, i, bar))
        self.assertEqual(bf(rf, "b1", "BF"), "NEW"); self.assertEqual(code(bf, rec(d, a), "b2", "BF"), "SIM_RECORDING_APPROVAL_ID_REUSED"); self.assertEqual(bf(rec(d, a), "b1", "BF"), "NEW")
if __name__ == "__main__": unittest.main()
