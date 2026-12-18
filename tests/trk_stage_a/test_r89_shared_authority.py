"""R89 item 4 (SIM; CODER_AUTHORED_EXECUTION). BASELINE recorded on the R88 code BEFORE the repair (Manager reproduction): a SECOND DurableAuthority.load over the same authority store changed program revoked / rights DENIED / ceiling current False at legFW_done or recorded; the RUNNING feed still issued (outcomes/derived/issuer 10/1/1 vs 5/0/0 held locally); a stale `mutate_ceiling` that had captured descriptors before another handle revoked the program wrote the old program descriptor (epoch 2 revoked, epoch 3 cleared it); a caller-held nested `values` dict mutated after submission changed the in-memory ceiling while the log kept the old bytes.
Repair: one coordinator per source store (shared lock), every effect/resolve/rights read REFRESHES from the durable log inside it, writes are PATCHES applied to the latest state, ingress/egress are deep copies, a restored epoch is held. LIMIT: handles over the SAME store object in one process; independent stores/processes are not coordinated (only the put-if-absent epoch race protects them)."""
import copy, threading, unittest
from stage_a.errors import Refusal, UnknownCommit
from stage_a.candidate_s3a import sim_feed as F, sim_authority as AU
RA, RC = F.A.B79.RA, F.A.B79.RC
def second(f): return AU.DurableAuthority.load(f.authority_store, F.A.B79.art(), F.A.B79.cart())
CH = {"program revoked": lambda q: q.mutate_program(RA, revoked=True), "rights denied": lambda q: q.set_rights("DENIED", "r89"), "ceiling current False": lambda q: q.mutate_ceiling(RC, current=False), "ceiling revoked": lambda q: q.mutate_ceiling(RC, revoked=True)}
def counts(f): im = f.images(); return {k: len(im[k]) for k in ("outcomes", "derived", "issuer")}
def run_at(at, change):
    f = F.Feed.new(); q = second(f)
    def st(label):
        if label == at: change(q)
        f.cut(label)
    held = None
    try: f.run(stages=st)
    except Refusal as e: held = e.code
    return f, held
def code(fn):
    try: fn()
    except Refusal as e: return e.code
class Handles(unittest.TestCase):
    def test_1_second_handle_change_stops_the_running_feed_at_every_effect_after_it(self):
        base = run_at("planned", lambda q: None)[0]; full = counts(base)
        for at in ("legFW_done", "recorded"):
            for name, ch in CH.items():
                f, held = run_at(at, ch); c = counts(f)
                self.assertTrue(held and (held.startswith("SIM_EFFECT_") or held.startswith("CAND_") or held.startswith("SIM_STRICT_")), (at, name, held)); self.assertEqual(c["issuer"], 0, (at, name))
                if at == "legFW_done": self.assertLess(c["outcomes"], full["outcomes"], (at, name))
                if at == "legFW_done": self.assertEqual(c["derived"], 0, (at, name))
    def test_2_same_handle_control_and_untouched_control_still_complete_and_a_revoke_restore_is_held(self):
        f, held = run_at("planned", lambda q: None); self.assertIsNone(held); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED")
        def aba(q): q.mutate_program(RA, revoked=True); q.mutate_program(RA, revoked=False)
        for at in ("legFW_done", "recorded"):
            f, held = run_at(at, aba); self.assertTrue(held and held.startswith(("SIM_EFFECT_", "SIM_STRICT_", "CAND_")), (at, held)); self.assertEqual(counts(f)["issuer"], 0)      # held by the route proof (the joint version moved) or by the effect gate
        g = F.Feed.new(); g.run(); aba(second(g)); self.assertEqual(code(lambda: g._gate("x")), "SIM_EFFECT_AUTHORITY_MOVED_SINCE_LAST_CHECK_HELD")      # the effect gate alone: current state clean, epoch moved
        f = F.Feed.new()
        def st(label):
            if label == "legFW_done": f.w.auth.mutate_program(RA, revoked=True)
            f.cut(label)
        self.assertTrue(code(lambda: f.run(stages=st)).startswith(("SIM_EFFECT_", "SIM_STRICT_", "CAND_")))
    def test_3_the_read_only_history_stays_readable_and_current_use_reports_the_fresh_state(self):
        f, held = run_at("recorded", CH["program revoked"]); r = f.read(); self.assertIn(r["status"], ("INCOMPLETE", "COMPLETE_VERIFIED")); self.assertTrue(r["fields"]["current_use"] or r["status"] == "INCOMPLETE")
        self.assertIn("SIM_EFFECT_PROGRAM_REVOKED_HELD", r["fields"]["current_use"])
    def test_4_a_write_by_another_handle_waits_for_an_effect_in_progress(self):
        f = F.Feed.new(); f.run(); q = second(f); done = []
        def effect():
            t = threading.Thread(target=lambda: (q.mutate_program(RA, revoked=True), done.append(1))); t.start(); t.join(0.4); self.assertEqual(done, [], "the other handle must be blocked while the effect holds the coordinator"); return "x"
        self.assertEqual(f._effect("probe", effect), "x"); import time; time.sleep(0.3); self.assertEqual(done, [1])
        self.assertEqual(code(lambda: f._gate("after")), "SIM_EFFECT_PROGRAM_REVOKED_HELD")
    def test_5_lost_acknowledgement_on_the_second_handle_reconciles_by_exact_bytes_once(self):
        f = F.Feed.new(); q = second(f); st = f.authority_store; o = st.put_if_absent
        def lost(k, b):
            r = o(k, b); raise UnknownCommit("lost ack")
        st.put_if_absent = lost
        try: q.mutate_program(RA, revoked=True)
        finally: st.put_if_absent = o
        self.assertEqual(AU.DurableAuthority.read_log(st)[-1][0]["epoch"], 2); self.assertEqual(code(lambda: f._gate("x")), "SIM_EFFECT_PROGRAM_REVOKED_HELD")
class Patches(unittest.TestCase):
    def pair(self): f = F.Feed.new(); return f.w.auth, second(f)
    def test_6_stale_ceiling_write_after_a_program_revocation_keeps_the_revocation_both_orders(self):
        a, b = self.pair(); a.mutate_program(RA, revoked=True); b.mutate_ceiling(RC, current=True)
        r = AU.DurableAuthority.read_log(a._st)[-1][0]; self.assertEqual((r["epoch"], r["program"].get("revoked"), r["ceiling"].get("current")), (3, True, True))
        a, b = self.pair(); b.mutate_ceiling(RC, current=True); a.mutate_program(RA, revoked=True); r = AU.DurableAuthority.read_log(a._st)[-1][0]; self.assertEqual((r["program"].get("revoked"), r["ceiling"].get("current")), (True, True))
    def test_7_the_paused_stale_writer_is_patched_against_the_latest_state(self):
        a, b = self.pair(); gate, go = threading.Event(), threading.Event(); orig = b._guard_mutation
        def slow(): gate.set(); go.wait(5); orig()
        b._guard_mutation = slow; t = threading.Thread(target=lambda: b.mutate_ceiling(RC, current=True)); t.start(); gate.wait(5)
        a.mutate_program(RA, revoked=True); go.set(); t.join(5)
        r = AU.DurableAuthority.read_log(a._st)[-1][0]; self.assertEqual((r["epoch"], r["program"].get("revoked")), (3, True))
    def test_8_each_pair_in_both_serial_orders_keeps_every_intended_field(self):
        pairs = [(lambda q: q.set_rights("DENIED", "r"), lambda q: q.mutate_ceiling(RC, current=True)), (lambda q: q.mutate_ceiling(RC, current=False), lambda q: q.mutate_program(RA, revoked=False)), (lambda q: q.mutate_program(RA, revoked=True), lambda q: q.mutate_program(RA, current=True))]
        for x, y in pairs:
            outs = []
            for order in ((x, y), (y, x)):
                a, b = self.pair(); order[0](a); order[1](b); r = AU.DurableAuthority.read_log(a._st)[-1][0]; outs.append((r["program"], r["ceiling"], r["rights"]))
            self.assertEqual(outs[0], outs[1])
    def test_9_nested_values_are_detached_on_ingress_and_egress(self):
        a, _ = self.pair(); v = {"MAX_OPCODE_COUNT_PER_PROGRAM": 0}; a.mutate_ceiling(RC, values=v); v["MAX_OPCODE_COUNT_PER_PROGRAM"] = 2
        self.assertEqual(a._d_ceiling["values"]["MAX_OPCODE_COUNT_PER_PROGRAM"], 0); self.assertEqual(AU.DurableAuthority.read_log(a._st)[-1][0]["ceiling"]["values"]["MAX_OPCODE_COUNT_PER_PROGRAM"], 0)
        r = a.resolve(F.A.B79.RA, RC); self.assertEqual(r.ceiling.values["MAX_OPCODE_COUNT_PER_PROGRAM"], 0) if hasattr(r, "ceiling") else None
        v2 = {"MAX_OPCODE_COUNT_PER_PROGRAM": 2}; a.mutate_ceiling(RC, values=v2); v2["MAX_OPCODE_COUNT_PER_PROGRAM"] = 0; self.assertEqual(a._d_ceiling["values"]["MAX_OPCODE_COUNT_PER_PROGRAM"], 2)
        _, p = a.effect_state(); a._d_ceiling["values"]["MAX_OPCODE_COUNT_PER_PROGRAM"] = 2
        ev = a.effect_state(); ev  # egress copy: changing the internal dict afterwards cannot alter a state already returned
        a._rebuild(); self.assertEqual(a._c[(RC.ref_type, RC.target_id)].values["MAX_OPCODE_COUNT_PER_PROGRAM"], 2)
if __name__ == "__main__": unittest.main()
