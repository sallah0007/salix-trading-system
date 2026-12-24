"""R84 item 3 (SIM; CODER_AUTHORED_EXECUTION): verified restore carried through to the actual opened strict world. Reproduced BASELINE (R83): an entry replaced AFTER verification passed require_*; an empty subset with known history returned FRESH_BOOTSTRAP; PENDING->DECIDED broke continuity. Repairs: immutable minted cuts re-verified at every gate, complete-role-set + empty-namespace proof bootstrap, typed per-prefix transitions, one opt-in non-test orchestration entry (`sim_open`)."""
import copy, json, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_restore as R, sim_open as O, sim_route as SR
from stage_a.storage import object_store as OS, authority_class as AC
from . import test_r83_restore as MV, r82_reopen as RO
from .test_r82_sealed_binding import mk

NAMES = MV.NAMES; code = MV.code; bits = MV.bits
def mkt():
    t = MV.Restore("test_8_fresh_bootstrap_is_explicit_and_established_history_is_never_a_fresh_start"); w = t.world(); return t, w
def OK(t): return dict(ok(t), expected_roles=NAMES)
def ok(t): return dict(trusted_hash=t.w2.witness_hash, latest_hash=t.w2.witness_hash, expect_namespace="NS1")
PF = R.EmptyNamespaceProof("NS1", NAMES, "EP-1")

class Cut(unittest.TestCase):
    def test_1_entry_swapped_after_verification_is_refused_at_every_gate_and_cannot_be_mutated_in_place(self):
        t, w = mkt(); cut = R.restore(t.good, t.w2, **ok(t)); R.require_replay(cut); R.require_fresh(cut)
        alt = mk(990., 3.); alt.consume("B", "a", 0); other = MV.plain(RO.images(alt)); key = sorted(k for k in t.good["outcomes"] if k.startswith("final-resolution/id/"))[0]
        self.assertIn(key, other["outcomes"]); self.assertNotEqual(other["outcomes"][key], t.good["outcomes"][key])
        with self.assertRaises(TypeError): cut.images["outcomes"][key] = other["outcomes"][key]                                       # the Manager mutation (nested map) is impossible
        with self.assertRaises(Refusal) as e: setattr(cut, "mode", R.FRESH)
        self.assertEqual(e.exception.code, "CAND_RESTORE_CUT_IMMUTABLE_HELD")
        forged = {n: dict(cut.images[n]) for n in NAMES}; forged["outcomes"][key] = other["outcomes"][key]
        object.__setattr__(cut, "_images", R._freeze(forged))                                                                          # a determined in-process swap AFTER the check
        for gate in (R.require_replay, R.require_fresh, lambda c: c.detached(), lambda c: c.verified()): self.assertEqual(code(gate, cut), "CAND_RESTORE_CUT_CHANGED_AFTER_VERIFICATION_HELD")
        self.assertEqual(code(R.restore, forged, t.w2, **ok(t)), "CAND_RESTORE_CONTENT_DIFFERS_HELD")                                 # restoring those bytes again is refused
    def test_2_lookalike_cut_is_not_a_cut_and_a_detached_copy_is_the_openers_own(self):
        t, w = mkt(); cut = R.restore(t.good, t.w2, **ok(t)); self.assertEqual(code(R.RestoredCut, R.REPLAY, t.good, "h", True, None), "CAND_RESTORE_CUT_NOT_MINTED_HELD")
        class Fake: mode = R.REPLAY; may_replay = may_fresh = True
        self.assertEqual((code(R.require_replay, Fake()), code(R.require_fresh, Fake())), ("CAND_RESTORE_CURRENTNESS_UNPROVEN_HELD", "CAND_RESTORE_ARCHIVAL_CUT_NOT_PERMITTED_FOR_FRESH_USE_HELD"))
        d1 = cut.detached(); d1["outcomes"].clear(); self.assertEqual(R.require_replay(cut), cut); self.assertEqual(len(cut.detached()["outcomes"]), len(t.good["outcomes"]))
    def test_3_bootstrap_needs_complete_roles_empty_proof_and_no_known_history(self):
        t, w = mkt(); empty = {n: {} for n in NAMES}; bs = dict(bootstrap=True, roles=NAMES, empty_proof=PF, expect_namespace="NS1")
        self.assertEqual(R.restore(empty, **bs).mode, R.FRESH)
        self.assertEqual(code(R.restore, {"rows": {}}, trusted_hash=t.w2.witness_hash, latest_hash=t.w2.witness_hash, **bs), "CAND_RESTORE_BOOTSTRAP_WITH_KNOWN_HISTORY_HELD")       # the Manager probe: known history + empty subset
        self.assertEqual(code(R.restore, {"rows": {}}, **bs), "CAND_RESTORE_BOOTSTRAP_ROLE_SET_INCOMPLETE_HELD")                          # lost roles are not an empty namespace
        self.assertEqual(code(R.restore, empty, trusted_hash=t.w2.witness_hash, **bs), "CAND_RESTORE_BOOTSTRAP_WITH_KNOWN_HISTORY_HELD")
        self.assertEqual(code(R.restore, empty, latest_hash=t.w2.witness_hash, **bs), "CAND_RESTORE_BOOTSTRAP_WITH_KNOWN_HISTORY_HELD")
        for bad in (dict(empty_proof=None), dict(empty_proof=R.EmptyNamespaceProof("OTHER", NAMES, "EP")), dict(empty_proof=R.EmptyNamespaceProof("NS1", NAMES[:2], "EP")), dict(empty_proof=R.EmptyNamespaceProof("NS1", NAMES, "")), dict(expect_namespace=None)):
            self.assertEqual(code(R.restore, empty, **dict(bs, **bad)), "CAND_RESTORE_EMPTY_NAMESPACE_PROOF_MISSING_HELD", repr(bad))
        for bad in (NAMES[:2], list(NAMES), NAMES + ("rows",), ()): self.assertEqual(code(R.restore, empty, **dict(bs, roles=bad)), "CAND_RESTORE_BOOTSTRAP_ROLE_SET_INCOMPLETE_HELD")
        self.assertEqual(code(R.restore, t.good, **bs), "CAND_RESTORE_BOOTSTRAP_ON_ESTABLISHED_HISTORY_HELD")

def pins_world():
    """a ledger over its OWN store + a reader for it: the durable PIN/operation records (the 'pins' role of a cut)"""
    inner = OS.InMemoryObjectStore(); return SR.PinLedger(AC.SimulationStore(inner)), inner
class Continuity(unittest.TestCase):
    def cap(self, inner, **kw): return R.capture({"pins": R.inmemory_reader(inner)}, witness_id=kw.pop("wid", "w"), namespace="NS1", **kw)
    def test_4_pending_to_decided_is_a_valid_transition_only_with_the_typed_rule_and_never_a_rollback_or_change(self):
        L, inner = pins_world(); L.pin("K", "bh", "p"); w1 = self.cap(inner); b1 = {"pins": {k: v[0] for k, v in inner._d.items()}}; c1 = R.restore(b1, w1, trusted_hash=w1.witness_hash, expect_namespace="NS1"); L.decided("K")
        T = {("pins", "sim-route/pin/"): R.pin_transition_ok}
        self.assertEqual(code(self.cap, inner, prior=w1, wid="w2"), "CAND_RESTORE_CONTINUITY_BROKEN_HELD")                                    # BASELINE: no typed rule -> the valid transition breaks continuity
        self.assertEqual(code(self.cap, inner, prior=w1, wid="w2", transitions=T), "CAND_RESTORE_CONTINUITY_BROKEN_HELD")                       # the rule alone is not enough: the OLD bytes must be supplied and match the prior witness
        w2 = self.cap(inner, prior=w1, wid="w2", transitions=T, prior_bytes=c1.images); self.assertEqual(w2.cut_seq, 2)
        self.assertEqual(code(self.cap, inner, prior=w1, wid="w2", transitions=T, prior_bytes={"pins": {k: v + b" " for k, v in b1["pins"].items()}}), "CAND_RESTORE_CONTINUITY_BROKEN_HELD")        # supplied old bytes that do not hash to the prior witness
        c2 = R.restore({"pins": {k: v[0] for k, v in inner._d.items()}}, w2, trusted_hash=w2.witness_hash, latest_hash=w2.witness_hash, expect_namespace="NS1"); k = next(iter(inner._d)); good = inner._d[k]
        def put(raw): inner._d[k] = (raw, good[1] + 1)
        d = json.loads(good[0]); put(json.dumps(dict(d, state="PENDING")).encode()); self.assertEqual(code(self.cap, inner, prior=w2, wid="w3", transitions=T, prior_bytes=c2.images), "CAND_RESTORE_CONTINUITY_BROKEN_HELD")        # DECIDED -> PENDING rollback
        put(json.dumps(dict(d, binding_hash="other")).encode()); self.assertEqual(code(self.cap, inner, prior=w2, wid="w3", transitions=T, prior_bytes=c2.images), "CAND_RESTORE_CONTINUITY_BROKEN_HELD")        # changed immutable content
        del inner._d[k]; self.assertEqual(code(self.cap, inner, prior=w2, wid="w3", transitions=T, prior_bytes=c2.images), "CAND_RESTORE_CONTINUITY_BROKEN_HELD")                                              # deletion
    def test_5_the_rule_applies_only_to_its_prefix_and_other_changed_keys_still_break_continuity(self):
        L, inner = pins_world(); L.pin("K", "bh", "p"); inner._d["x/immutable"] = (b"1", 1); w1 = self.cap(inner); c1 = {"pins": {k: v[0] for k, v in inner._d.items()}}; L.decided("K"); inner._d["x/immutable"] = (b"2", 2)
        T = {("pins", "sim-route/pin/"): R.pin_transition_ok}
        self.assertEqual(code(self.cap, inner, prior=w1, wid="w2", transitions=T, prior_bytes=c1), "CAND_RESTORE_CONTINUITY_BROKEN_HELD")        # no global exemption of mutable keys
        self.assertEqual(R.pin_transition_ok(b"{", b"{"), False); self.assertEqual(R.op_transition_ok(b"[]", b"[]"), False)
    def test_6_operation_records_only_move_forward(self):
        o = {"op": "o", "key": "K", "binding_hash": "b", "row": "r", "kinds": ["FW", "ML"], "basis": "x", "complete": False, "legs": {"FW": {"state": "PENDING", "receipt": ""}, "ML": {"state": "PENDING", "receipt": ""}}}
        def j(x): return json.dumps(x).encode()
        fw = copy.deepcopy(o); fw["legs"]["FW"] = {"state": "DONE", "receipt": "a" * 64}; both = copy.deepcopy(fw); both["legs"]["ML"] = {"state": "DONE", "receipt": "b" * 64}; both["complete"] = True
        self.assertTrue(R.op_transition_ok(j(o), j(fw))); self.assertTrue(R.op_transition_ok(j(fw), j(both)))
        back = copy.deepcopy(fw); back["legs"]["FW"] = {"state": "PENDING", "receipt": ""}; self.assertFalse(R.op_transition_ok(j(fw), j(back)))                                   # DONE never rolls back
        rew = copy.deepcopy(fw); rew["legs"]["FW"] = {"state": "DONE", "receipt": "c" * 64}; self.assertFalse(R.op_transition_ok(j(fw), j(rew)))                                          # a saved final is never rewritten
        unc = copy.deepcopy(both); unc["complete"] = False; self.assertFalse(R.op_transition_ok(j(both), j(unc)))
        row = copy.deepcopy(fw); row["row"] = "other"; self.assertFalse(R.op_transition_ok(j(fw), j(row)))

class Opened(unittest.TestCase):
    def comp(self, t, w, log=None):
        def compose(stores):
            if log is not None: log.append("compose")
            return RO.reopen(w, MV.raw({n: stores[n] for n in NAMES}), type(t))
        rd = lambda n: {"rows": R.inmemory_reader(n.a.rig.store), "outcomes": R.inmemory_reader(n.a.raws["B"]), "core": R.inmemory_reader(n.c._j._s)}
        return compose, rd
    def test_7_open_replay_replays_saved_decisions_and_takes_new_ones_with_no_live_objects_and_survives_two_restarts(self):
        t, w = mkt(); compose, rd = self.comp(t, w); ref = bits(w.out)
        ow = O.open_replay(t.good, t.w2, compose=compose, readers_of=rd, **OK(t)); self.assertEqual((ow.mode, ow.witness_hash), (R.REPLAY, t.w2.witness_hash)); n = ow.world
        self.assertEqual(bits(n.consume("B", "a", 0, pending=False)), ref); self.assertEqual(bits(n.consume("B", "z", 0)), (("405c400000000000",) * 2))
        again = O.open_replay(t.good, t.w2, compose=compose, readers_of=rd, **OK(t)).world; self.assertEqual(bits(again.consume("B", "a", 0, pending=False)), ref)             # a second restart from the SAME verified image: the first world's new decision did not leak
        self.assertEqual(len(again.a.raws["B"]._d), len(t.good["outcomes"]))
    def test_8_every_refusal_happens_before_compose_and_a_lost_core_head_is_never_recreated(self):
        t, w = mkt(); log = []; compose, rd = self.comp(t, w, log); lost = copy.deepcopy(t.good); hk = [k for k in lost["core"] if "/head/" in k][0]; del lost["core"][hk]
        self.assertEqual(code(O.open_replay, lost, t.w2, compose=compose, readers_of=rd, **OK(t)), "CAND_RESTORE_IMAGE_BEHIND_WITNESS_HELD")
        mixed = copy.deepcopy(t.good); k = sorted(mixed["outcomes"])[0]; mixed["outcomes"][k] = mixed["outcomes"][k] + b" "; self.assertEqual(code(O.open_replay, mixed, t.w2, compose=compose, readers_of=rd, **OK(t)), "CAND_RESTORE_CONTENT_DIFFERS_HELD")
        self.assertEqual(code(O.open_replay, MV.plain(t.img_pub), t.w1, trusted_hash=t.w1.witness_hash, latest_hash=t.w2.witness_hash, expect_namespace="NS1", expected_roles=NAMES, compose=compose, readers_of=rd), "CAND_RESTORE_CURRENTNESS_UNPROVEN_HELD")     # stale prefix: archival only
        self.assertEqual(code(O.open_replay, t.good, t.w2, trusted_hash=t.w2.witness_hash, latest_hash=t.w2.witness_hash, expect_namespace="OTHER", expected_roles=NAMES, compose=compose, readers_of=rd), "CAND_RESTORE_FOREIGN_WITNESS_HELD")
        self.assertEqual(log, [])                                                                                                           # compose never ran
    def test_9_a_write_during_open_other_than_a_head_is_refused(self):
        t, w = mkt(); compose, rd = self.comp(t, w)
        def noisy(stores): n = compose(stores); n.a.raws["B"]._d["final-resolution/id/INJECTED"] = (b"x", 1); return n
        self.assertEqual(code(O.open_replay, t.good, t.w2, compose=noisy, readers_of=rd, **OK(t)), "CAND_OPEN_STORE_MUTATED_DURING_OPEN_HELD")
        def noisy2(stores): n = compose(stores); n.a.raws["B"]._d.pop(sorted(n.a.raws["B"]._d)[0]); return n
        self.assertEqual(code(O.open_replay, t.good, t.w2, compose=noisy2, readers_of=rd, **OK(t)), "CAND_OPEN_STORE_MUTATED_DURING_OPEN_HELD")
        self.assertEqual(code(O.open_replay, t.good, t.w2, compose=compose, readers_of=lambda n: {"rows": rd(n)["rows"]}, **OK(t)), "CAND_OPEN_ROLE_SET_DIFFERS_HELD")
    def test_10_open_fresh_requires_empty_stores_and_writes_before_the_first_decision_are_held(self):
        empty = {n: {} for n in NAMES}; seen = []
        compose = lambda stores: seen.append(stores) or {n: dict(stores[n]) for n in NAMES}; rd = lambda wd: {n: (lambda n=n: dict(wd[n])) for n in NAMES}
        ow = O.open_fresh(empty, roles=NAMES, empty_proof=PF, expect_namespace="NS1", expected_roles=NAMES, compose=compose, readers_of=rd); self.assertEqual(ow.mode, R.FRESH)
        bad = lambda stores: {**{n: dict(stores[n]) for n in NAMES}, "rows": {"k": b"v"}}
        self.assertEqual(code(O.open_fresh, empty, roles=NAMES, empty_proof=PF, expect_namespace="NS1", expected_roles=NAMES, compose=bad, readers_of=rd), "CAND_OPEN_STORE_MUTATED_DURING_OPEN_HELD")
        self.assertEqual(code(O.open_fresh, {"rows": {}}, roles=NAMES, empty_proof=PF, expect_namespace="NS1", expected_roles=NAMES, compose=compose, readers_of=rd), "CAND_RESTORE_BOOTSTRAP_ROLE_SET_INCOMPLETE_HELD")
    def test_11_independent_arithmetic_from_the_sealed_bytes_matches_every_receipt_after_the_orchestrated_restore(self):
        import re, struct
        t, w = mkt(); compose, rd = self.comp(t, w); ow = O.open_replay(t.good, t.w2, compose=compose, readers_of=rd, **OK(t)); n = ow.world
        pays = [bytes.fromhex(m.group(1).decode()) for v in t.good["core"].values() for m in re.finditer(rb'payload_hex\\":\\"([0-9a-f]+)', v)]; self.assertTrue(pays)
        sums = sorted(float(m.group(1)) + float(m.group(2)) for p in pays for m in [re.fullmatch(rb"x=([0-9.]+);y=([0-9.]+);", p)] if m); self.assertIn(113.0, sums)            # literal arithmetic over the SEALED payload bytes (hex-decoded from the verified image's Core journal)
        lit = struct.pack(">d", 113.0).hex(); self.assertEqual(lit, "405c400000000000")
        old = n.consume("B", "a", 0, pending=False); new = n.consume("B", "z", 0); self.assertEqual((bits(old), bits(new)), ((lit, lit), (lit, lit)))                                  # replayed AND new receipts, same one world
        self.assertEqual(R.require_replay(R.restore(t.good, t.w2, **ok(t))).witness_hash, ow.witness_hash)
if __name__ == "__main__": unittest.main()
