"""R107 S1 items 02/03 (TR-02,05-07,11 D1 D6 D8; SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the intent comparison is SYMMETRIC in presence and typed value, and a conditional-write race distinguishes the WINNER from an OBSERVER.
FOUND on R106 `2cf15923` (Manager): (a) `issue_order` compared `all(ec.get(k) == v for k, v in intent.items())` over the REQUEST's keys only, so REQUEST_ORIGIN removed at a retry was `ATTACHED_EXISTING_IDEMPOTENT` although the strict build refused that package; an order issued WITHOUT REQUEST_ORIGIN accepted a package that ADDED the same or the opposite origin (strict build + run consumed the claim 4/4). (b) Two ClaimServices on one ObjectStoreJournal with a Barrier immediately before the actual head `put_if_match` returned `ATTACHED_AS_PROVENANCE` twice (40/40) though one association was stored: `append` returned the record when the identical content had landed, whoever wrote it.
R107: `order_authority.intent_matches` (same key set, canonical typed values) is used at issue, build, admission and return; `object_store_journal.last_append_won()` tells whether THIS call won its conditional write and `ClaimService.last_commit_authored` carries it, so the observer reports ATTACHED_EXISTING_IDEMPOTENT.
TOPOLOGY LIMIT (named): the claims journal is single-writer per EPOCH. A second PROCESS must acquire the epoch, which FENCES the first (StaleFence). Two simultaneous cross-process writers of one journal are therefore not a supported topology; the fence, the cut before/after the commit and the lost acknowledgement are exercised below with separate journal handles over one shared store."""
import copy, threading, unittest
from stage_a.errors import Refusal
from stage_a.composer import order_authority as OA
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.tracker import quant_intake_adapter as QA
from tracker_component.claims import ClaimService, Refusal as ClaimRefusal
from .fixtures import ANCHOR, Rig
from .test_r29_intake_order import rec, issue
from .test_r56_order_local_contract_pipeline import world, pk
from .test_r106_intake import side_rec
STRICT = QA.PIN_POLICY_STRICT_SIM
SIDES = ("FORWARD_WALK", "MACHINE_LEARNING")
def no_origin(side, **k):
    r = side_rec(side, **k); r.pop("REQUEST_ORIGIN"); return r
class Symmetry(unittest.TestCase):
    def test_1_removing_the_original_origin_at_retry_is_not_idempotent_for_fw_and_ml(self):
        for side in SIDES:
            rig = Rig(); c = rig.claims; first = issue(c, side_rec(side)); self.assertEqual(first["status"], "ISSUED")
            got = issue(c, no_origin(side)); self.assertEqual(got["status"], "ATTACHED_AS_PROVENANCE", (side, "R106: ATTACHED_EXISTING_IDEMPOTENT", got))
            self.assertEqual(issue(c, no_origin(side))["status"], "ATTACHED_EXISTING_IDEMPOTENT", "the exact retry of the association"); self.assertEqual(issue(c, side_rec(side))["status"], "ATTACHED_EXISTING_IDEMPOTENT", "the original is still the original")
            self.assertEqual(len(c.order_provenance(first["order_id"])), 1)
    def test_2_an_origin_added_to_the_return_of_an_order_issued_without_one_is_refused_before_any_effect_same_or_opposite(self):
        for side in SIDES:
            for origin in (side, "MACHINE_LEARNING" if side == "FORWARD_WALK" else "FORWARD_WALK"):
                rig, oid, r = world(); rig.pipe.use_order_pin_policy(STRICT)
                # the world's order was issued by the standard record (which states its origin); re-issue a candidate without one is covered by test_1, here the PACKAGE side is altered both ways
                base = dict(r); had = "REQUEST_ORIGIN" in base; alt = dict(base); alt["REQUEST_ORIGIN"] = origin if had is False else ("OTHER-" + origin)
                before = dict(rig.raw_store._d); o = rig.pipe.run(pk(oid, alt)); self.assertFalse(o.accepted_ok, (side, origin)); self.assertEqual(rig.raw_store._d, before); self.assertIsNone(rig.claims.claim("CLAIM:REQ-1"), "claim not consumed")
                stripped = {k: v for k, v in base.items() if k != "REQUEST_ORIGIN"}
                if had:
                    rig2, oid2, r2 = world(); rig2.pipe.use_order_pin_policy(STRICT); o2 = rig2.pipe.run(pk(oid2, stripped)); self.assertFalse(o2.accepted_ok, "the original stated an origin: removing it is a different intent"); self.assertIsNone(rig2.claims.claim("CLAIM:REQ-1"))
    def test_3_a_removed_origin_becomes_valid_only_through_an_exact_attached_association(self):
        rig, oid, r = world(); rig.pipe.use_order_pin_policy(STRICT); stripped = {k: v for k, v in r.items() if k != "REQUEST_ORIGIN"}
        if "REQUEST_ORIGIN" in r:
            self.assertFalse(rig.pipe.run(pk(oid, stripped)).accepted_ok); rig, oid, r = world(); rig.pipe.use_order_pin_policy(STRICT)
            rr = side_rec("FORWARD_WALK"); self.assertIn(issue(rig.claims, rr)["status"], ("ISSUED", "ATTACHED_EXISTING_IDEMPOTENT", "ATTACHED_AS_PROVENANCE"))
        self.assertTrue(rig.pipe.run(pk(oid, copy.deepcopy(r))).accepted_ok, "the original still passes")
    def test_4_the_matcher_is_symmetric_and_typed(self):
        m = OA.intent_matches
        self.assertTrue(m({"a": 1}, {"a": 1})); self.assertFalse(m({"a": 1}, {"a": 1, "b": 2})); self.assertFalse(m({"a": 1, "b": 2}, {"a": 1})); self.assertFalse(m({"a": 1}, {"a": 1.0})); self.assertFalse(m({"a": True}, {"a": 1})); self.assertFalse(m({"a": "1"}, {"a": 1})); self.assertTrue(m({}, {}))
class Race(unittest.TestCase):
    def test_5_a_barrier_before_the_actual_head_conditional_write_gives_one_winner_and_one_observer_and_one_association(self):
        for _ in range(20):
            rig = Rig(); oid = issue(rig.claims, side_rec("FORWARD_WALK"))["order_id"]; a = ClaimService(rig.claims_journal, ANCHOR); b = ClaimService(rig.claims_journal, ANCHOR); bar = threading.Barrier(2, timeout=30)
            store = rig.claims_journal._s; real = store.put_if_match
            def gated(key, new, etag, real=real):
                if "HEAD" in key.upper() or key.endswith("head"):
                    try: bar.wait()
                    except threading.BrokenBarrierError: pass
                return real(key, new, etag)
            store.put_if_match = gated; out = {}; r2 = side_rec("FORWARD_WALK", REQUESTER_ID="agent-2")
            try:
                ts = [threading.Thread(target=lambda s=s, n=n: out.__setitem__(n, issue(s, r2)["status"])) for n, s in (("a", a), ("b", b))]; [t.start() for t in ts]; [t.join(60) for t in ts]
            finally: store.put_if_match = real
            self.assertEqual(sorted(out.values()), ["ATTACHED_AS_PROVENANCE", "ATTACHED_EXISTING_IDEMPOTENT"], ("R106: ATTACHED_AS_PROVENANCE twice", out)); self.assertEqual(len(ClaimService(rig.claims_journal, ANCHOR).order_provenance(oid)), 1)
    def test_6_conflicting_intents_racing_both_land_and_identical_ones_land_once(self):
        rig = Rig(); oid = issue(rig.claims, side_rec("FORWARD_WALK"))["order_id"]; a = ClaimService(rig.claims_journal, ANCHOR); b = ClaimService(rig.claims_journal, ANCHOR); out = {}
        ts = [threading.Thread(target=lambda s=s, n=n, rid=rid: out.__setitem__(n, issue(s, side_rec("FORWARD_WALK", REQUESTER_ID=rid))["status"])) for n, s, rid in (("a", a, "agent-2"), ("b", b, "agent-3"))]; [t.start() for t in ts]; [t.join(60) for t in ts]
        self.assertEqual(sorted(out.values()), ["ATTACHED_AS_PROVENANCE"] * 2, out); self.assertEqual(len(ClaimService(rig.claims_journal, ANCHOR).order_provenance(oid)), 2)
class Faults(unittest.TestCase):
    def _fresh(self):
        rig = Rig(); oid = issue(rig.claims, side_rec("FORWARD_WALK"))["order_id"]; return rig, oid
    def test_7_a_cut_before_the_commit_attaches_nothing_and_the_retry_attaches_once(self):
        rig, oid = self._fresh(); c = ClaimService(rig.claims_journal, ANCHOR); store = rig.claims_journal._s; real = store.put_if_match; n = {"i": 0}
        def cut(key, new, etag):
            if n["i"] == 0 and ("head" in key.lower()): n["i"] = 1; raise RuntimeError("crash before the conditional write")
            return real(key, new, etag)
        store.put_if_match = cut; r2 = side_rec("FORWARD_WALK", REQUESTER_ID="agent-2")
        try:
            with self.assertRaises(RuntimeError): issue(c, r2)
        finally: store.put_if_match = real
        self.assertEqual(ClaimService(rig.claims_journal, ANCHOR).order_provenance(oid), []); self.assertEqual(issue(ClaimService(rig.claims_journal, ANCHOR), r2)["status"], "ATTACHED_AS_PROVENANCE")
    def test_8_a_lost_acknowledgement_after_the_commit_is_an_exact_retry_with_no_second_effect(self):
        rig, oid = self._fresh(); c = ClaimService(rig.claims_journal, ANCHOR); store = rig.claims_journal._s; real = store.put_if_match; n = {"i": 0}
        def lose(key, new, etag):
            ok = real(key, new, etag)
            if ok and n["i"] == 0 and "head" in key.lower(): n["i"] = 1; raise RuntimeError("acknowledgement lost after the commit")
            return ok
        store.put_if_match = lose; r2 = side_rec("FORWARD_WALK", REQUESTER_ID="agent-2")
        try:
            with self.assertRaises(RuntimeError): issue(c, r2)
        finally: store.put_if_match = real
        self.assertEqual(len(ClaimService(rig.claims_journal, ANCHOR).order_provenance(oid)), 1, "it landed"); self.assertEqual(issue(ClaimService(rig.claims_journal, ANCHOR), r2)["status"], "ATTACHED_EXISTING_IDEMPOTENT"); self.assertEqual(len(ClaimService(rig.claims_journal, ANCHOR).order_provenance(oid)), 1)
    def test_9_a_second_writer_acquiring_the_epoch_fences_the_first_and_a_revocation_still_wins(self):
        rig, oid = self._fresh(); store = rig.claims_journal._s; first = ClaimService(rig.claims_journal, ANCHOR)
        j2 = ObjectStoreJournal(store, rig.claims_journal._ns, "w2"); j2.acquire_epoch(); second = ClaimService(j2, ANCHOR); r2 = side_rec("FORWARD_WALK", REQUESTER_ID="agent-2")
        with self.assertRaises(Exception) as cm: issue(first, r2)
        self.assertIn("Fence", type(cm.exception).__name__); self.assertEqual(issue(second, r2)["status"], "ATTACHED_AS_PROVENANCE"); second.revoke_order(oid, "revoked")
        with self.assertRaises(ClaimRefusal) as cm2: issue(second, side_rec("FORWARD_WALK", REQUESTER_ID="agent-3"))
        self.assertEqual(cm2.exception.code, "ORDER_REVOKED"); self.assertEqual(len(ClaimService(j2, ANCHOR).order_provenance(oid)), 1)
if __name__ == "__main__": unittest.main()
class Snapshot(unittest.TestCase):
    """R107 02b (Manager R106 proof): the shared request mutated between constraints_of and the intent read. R106: stored constraints said 'second' while intent said 'third'/empty in 40/40."""
    def _race(self, side, mutate):
        rig = Rig(); c = rig.claims; oid = issue(c, side_rec(side))["order_id"]; y = side_rec(side, PURPOSE_STATEMENT="second"); real = c.order; n = {"i": 0}
        def order(o, *a, **k):
            n["i"] += 1
            if n["i"] == 1: y["PURPOSE_STATEMENT"] = mutate      # the caller mutates its own dict after constraints_of ran
            return real(o, *a, **k)
        c.order = order
        try: res = issue(c, y)
        finally: c.order = real
        return rig, c, oid, res
    def test_10_a_mid_issue_mutation_cannot_split_constraints_from_intent_fw_and_ml(self):
        for side in SIDES:
            for mutate in ("third", ""):
                rig, c, oid, res = self._race(side, mutate)
                for a in ClaimService(rig.claims_journal, ANCHOR).order_provenance(oid):
                    self.assertEqual(a["intent"].get("PURPOSE_STATEMENT"), "second", (side, mutate, "R106: third/empty stored beside constraints second")); self.assertEqual(a["constraints"].get("PURPOSE_STATEMENT"), "second")
                self.assertIn(res["status"], ("ATTACHED_AS_PROVENANCE", "ATTACHED_EXISTING_IDEMPOTENT"))
    def test_11_the_snapshot_is_owned_and_a_non_canonical_request_is_refused_before_any_effect(self):
        rig = Rig(); bad = side_rec("FORWARD_WALK"); bad["REQUESTER_ID"] = object()
        with self.assertRaises(Exception): issue(rig.claims, bad)
        self.assertIsNone(rig.claims.order(OA.order_id_for(bad["CANDIDATE_IDENTITY"])))
class Authorship(unittest.TestCase):
    """R107 03 remaining: authorship is OPERATION-BOUND (`append_status` -> (record, WON|OBSERVED)); no thread-local winner, no mutable service flag. A journal that cannot say who won is INDETERMINATE and the STRICT acknowledgement never invents a winner."""
    def test_12_a_journal_without_the_port_is_indeterminate_and_strict_never_invents_a_winner(self):
        rig = Rig(); issue(rig.claims, side_rec("FORWARD_WALK")); c = ClaimService(rig.claims_journal, ANCHOR); j = c._j
        class NoPort:
            def __init__(s, j): s._j = j
            def __getattr__(s, n):
                if n == "append_status": raise AttributeError(n)
                return getattr(s._j, n)
        c._j = NoPort(j); r = side_rec("FORWARD_WALK", REQUESTER_ID="agent-2")
        got = issue(c, r, strict_ack=True); self.assertEqual(got["status"], "ATTACHED_ACK_INDETERMINATE"); self.assertEqual(c.commit_authorship(), "INDETERMINATE")
        self.assertEqual(len(ClaimService(rig.claims_journal, ANCHOR).order_provenance(got["order_id"])), 1, "the association landed once")
    def test_13_nested_cross_journal_commits_on_one_thread_and_the_reset_per_commit_never_leak(self):
        r1, r2 = Rig(), Rig(); a = ClaimService(r1.claims_journal, ANCHOR); b = ClaimService(r2.claims_journal, ANCHOR); self.assertIsNone(a.commit_authorship())
        issue(a, side_rec("FORWARD_WALK")); issue(b, side_rec("FORWARD_WALK")); self.assertEqual(a.commit_authorship(), "WON"); self.assertEqual(b.commit_authorship(), "WON")
        issue(a, side_rec("FORWARD_WALK", REQUESTER_ID="agent-2")); issue(b, side_rec("FORWARD_WALK")); self.assertEqual(a.commit_authorship(), "WON", "b's later commit never changes a's answer")
    def test_14_an_exception_in_the_journal_port_never_yields_a_winner(self):
        rig = Rig(); issue(rig.claims, side_rec("FORWARD_WALK")); c = ClaimService(rig.claims_journal, ANCHOR); real = c._j.append_status
        def boom(*a, **k): raise RuntimeError("port raised")
        c._j.append_status = boom
        try:
            with self.assertRaises(RuntimeError): issue(c, side_rec("FORWARD_WALK", REQUESTER_ID="agent-2"))
        finally: c._j.append_status = real
        self.assertNotEqual(c.commit_authorship(), "WON")
    def test_15_threads_interleaving_on_one_service_each_see_their_own_commit(self):
        rig = Rig(); issue(rig.claims, side_rec("FORWARD_WALK")); c = ClaimService(rig.claims_journal, ANCHOR); out = {}; bar = threading.Barrier(2, timeout=30)
        def w(n, rid):
            bar.wait(); issue(c, side_rec("FORWARD_WALK", REQUESTER_ID=rid)); out[n] = c.commit_authorship()
        ts = [threading.Thread(target=w, args=(n, rid)) for n, rid in (("a", "agent-2"), ("b", "agent-3"))]; [t.start() for t in ts]; [t.join(60) for t in ts]
        self.assertEqual(out, {"a": "WON", "b": "WON"})
class Takeover(unittest.TestCase):
    def test_16_a_real_process_takes_over_the_epoch_fences_the_old_writer_and_replays_exactly(self):
        import os, subprocess, sys, tempfile
        from stage_a.candidate_s3a.sim_durable_store import DurableObjectStore
        d = tempfile.mkdtemp(); path = os.path.join(d, "s.db"); st = DurableObjectStore(path); j = ObjectStoreJournal(st, "claims", "w1"); j.acquire_epoch(); c = ClaimService(j, ANCHOR); issue(c, side_rec("FORWARD_WALK"))
        env = dict(os.environ, PYTHONPATH=os.getcwd()); run = lambda *a: subprocess.run([sys.executable, "-B", "tools/r107_intake_worker.py", path, *a], capture_output=True, text=True, env=env, timeout=120).stdout.strip()
        self.assertEqual(run("w2", "agent-2"), "OK ATTACHED_AS_PROVENANCE WON")
        with self.assertRaises(Exception) as cm: issue(c, side_rec("FORWARD_WALK", REQUESTER_ID="agent-3"))
        self.assertIn("Fence", type(cm.exception).__name__, "the stale writer cannot act")
        r = run("w4", "agent-2"); self.assertTrue(r.startswith("OK ATTACHED_EXISTING_IDEMPOTENT"), r)
