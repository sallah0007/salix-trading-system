"""R96 item 11 (SIM; CODER_AUTHORED_EXECUTION; every value SYNTHETIC; no source, clock, key or policy appointed; UNQUALIFIED). The Manager reproduced on R95: a provider publication REVOKED from a second thread after the strict read and before the writes was still adopted (fresh wrote 3, retry 1, VERIFIED (1,1) despite the withdrawal); a plain callback returning a cached deepcopy became VERIFIED when only `strict_governed=True` was set on it. REPAIR (SIM): (a) a provider-ledger USE FENCE is held from the strict read through the commit and every ledger append takes the same fence with a BOUNDED wait, so a withdrawal that arrives inside the section is REFUSED visibly (typed) and applies AFTER the commit, and one that landed before is seen by the strict read (held, zero writes); (b) one more read of the provider immediately before the writes under the fence; (c) a strict provider is recognised only by TYPE (`StrictProvider`), never by an attribute a callback can set. Previous committed history stays readable (`read()`); only a NEW use after a withdrawal is held; restoration needs a NEW anchor. LIMIT: the fence is in-process (the SIM store has no cross-process conditional write): it is a SIM serialisation, not a durability or exactly-once claim."""
import copy, threading, unittest
from stage_a.candidate_s3a import sim_provider as PV, sim_ml_composition as M
from .r91_world import world, cold, snap, changed, go, code, PAIR, RB
from .test_r92_provider import ids, ledger_for, prov
from .test_r94_provider import crash_at_with
class Race(unittest.TestCase):
    def setUp(self): self.old = getattr(PV, "FENCE_WAIT", None); PV.FENCE_WAIT = 0.4; M.HOOKS.clear()
    def tearDown(self): M.HOOKS.clear(); PV.FENCE_WAIT = self.old if self.old is not None else 3.0
    def revoker(self, L, fid, ver, out, hold_main=True):
        L2 = PV.ProviderLedger(L.st, L.src)
        def run():
            try: L2.revoke((fid, ver), ver); out.append("REVOKED")
            except Exception as e: out.append(type(e).__name__ + ":" + str(getattr(e, "code", e))[:80])
        def hook():
            t = threading.Thread(target=run); t.start(); t.join(5)      # the hook waits for the other thread with a TIMEOUT (a join without one is the deadlock the fence must not cause)
            out.append("JOINED")
        return hook
    def test_1_a_withdrawal_inside_the_fresh_section_is_refused_visibly_and_applies_after_the_commit_history_stays_readable(self):
        f, c = world(True); fid, ver, ev = ids(); L, v = ledger_for(c, available_at=9); p = prov(L, v); out = []
        M.HOOKS["before_adopt"] = self.revoker(L, fid, v, out); r = code(go, c, readback=p); M.HOOKS.clear()
        self.assertIsNone(r, r); self.assertEqual((c.effects(), c.read()["status"]), ((1, 1), "VERIFIED"))      # the use that began BEFORE the withdrawal completes consistently
        self.assertTrue(any("FENCED" in x for x in out), out); self.assertNotIn("REVOKED", out)      # the withdrawal was refused with a typed reason, never silently lost
        L.revoke((fid, v), v)      # now (after the commit) it applies
        self.assertEqual(c.read()["status"], "VERIFIED")      # the previous historical effect is not rewritten
        f2, c2 = cold(f); self.assertEqual(c2.read()["status"], "VERIFIED")
    def test_2_after_a_withdrawal_a_NEW_use_is_held_with_zero_writes_and_restoration_needs_a_new_anchor(self):
        f, c = world(True); fid, ver, ev = ids(); L, v = ledger_for(c, available_at=9); p = prov(L, v); L.revoke((fid, v), v); b = snap(f)
        r = code(go, c, readback=p); self.assertTrue(r and ("UNKNOWN_OR_REVOKED" in r or "HEAD_DIFFERS" in r), r); self.assertEqual((c.effects(), changed(b, snap(f))), ((0, 0), {}))
        L.restore((fid, v), v); r = code(go, c, readback=p); self.assertTrue(r and "HEAD_DIFFERS" in r, r); self.assertEqual(c.effects(), (0, 0))      # the OLD anchor never works again (no ABA)
        p2 = prov(L, v); self.assertIsNone(code(go, c, readback=p2)); self.assertEqual((c.effects(), c.read()["status"]), ((1, 1), "VERIFIED"))      # fresh evidence restores
    def test_3_a_prepared_retry_has_the_same_protection_and_no_orphan_fresh_effects(self):
        f, c = world(True); fid, ver, ev = ids(); L, v = ledger_for(c, available_at=9); p = prov(L, v); crash_at_with(c, p); g, c2 = cold(f); self.assertEqual(c2.read()["status"], "INCOMPLETE")
        out = []; M.HOOKS["before_adopt"] = self.revoker(L, fid, v, out); r = code(go, c2, readback=p); M.HOOKS.clear()
        self.assertIsNone(r, r); self.assertTrue(any("FENCED" in x for x in out), out); self.assertEqual(c2.read()["status"], "VERIFIED")
        # order 2: the withdrawal LANDS first -> the prepared completion is held, no commit written
        f3, c3 = world(True); L3, v3 = ledger_for(c3, available_at=9); p3 = prov(L3, v3); crash_at_with(c3, p3); g3, c4 = cold(f3); L3.revoke((fid, v3), v3); b = snap(g3)
        r = code(go, c4, readback=p3); self.assertTrue(r, r); self.assertEqual(changed(b, snap(g3)), {}); self.assertEqual(c4.read()["status"], "INCOMPLETE")
    def test_4_a_same_thread_withdrawal_inside_the_section_is_caught_by_the_final_read_before_the_writes(self):
        f, c = world(True); fid, ver, ev = ids(); L, v = ledger_for(c, available_at=9); p = prov(L, v); b = snap(f)
        M.HOOKS["before_adopt"] = lambda: L.revoke((fid, v), v); r = code(go, c, readback=p); M.HOOKS.clear()
        self.assertTrue(r, r); self.assertEqual((c.effects(), changed(b, snap(f))), ((0, 0), {}))      # no orphan fresh effects
class Attestation(unittest.TestCase):
    def setUp(self): M.HOOKS.clear()
    def test_5_a_callback_that_sets_strict_governed_is_not_a_strict_provider_on_a_strict_prepared_request(self):
        f, c = world(True); fid, ver, ev = ids(); L, v = ledger_for(c, available_at=9); p = prov(L, v)
        data = p(fid, v, ev); crash_at_with(c, p); L.revoke((fid, v), v)      # prepared through a STRICT provider, then withdrawn
        def cached(a, b, e): return copy.deepcopy(data)
        g, c2 = cold(f); b = snap(g); plain = code(go, c2, readback=cached); self.assertTrue(plain and "DOWNGRADED" in plain, plain); self.assertEqual(changed(b, snap(g)), {})      # plain is held
        cached.strict_governed = True; r = code(go, c2, readback=cached); self.assertTrue(r and "DOWNGRADED" in r, r); self.assertEqual(changed(b, snap(g)), {}); self.assertEqual(c2.read()["status"], "INCOMPLETE")      # the attribute alone never upgrades it (R95: VERIFIED)
        self.assertFalse(PV.is_strict(cached))
    def test_6_the_genuine_old_and_new_anchors_are_held_after_a_withdrawal(self):
        f, c = world(True); fid, ver, ev = ids(); L, v = ledger_for(c, available_at=9); old = prov(L, v); L.revoke((fid, v), v); new = prov(L, v)
        for p in (old, new): r = code(go, c, readback=p); self.assertTrue(r, r); self.assertEqual(c.effects(), (0, 0))
if __name__ == "__main__": unittest.main()
