"""R85 item 7 (SIM; CODER_AUTHORED_EXECUTION): the open and the capture enforce the EXACT externally supplied role set; a journal head is verified from journal contents (epoch may rise at open, growth only at a later cut, never deletion, malformed bytes, rollback, fork or an unreferenced record); an operation record transition must itself be a valid record."""
import copy, json, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_restore as R, sim_open as O, sim_route as SR

HEX = "0123456789abcdef" * 4
def hh(i): return ("%064x" % i)
def _chain(n=4):
    """R87: REAL hash-linked records (the strict capture/open now validate the accepted chain, so a fixture must hold valid records)"""
    from tracker_component.journal_port import record_hash, GENESIS_HASH
    out, prev = {}, GENESIS_HASH
    for q in range(1, n + 1):
        body = json.dumps({"q": q}, separators=(",", ":")); h = record_hash(q, prev, "X", body)
        out[q] = (h, json.dumps({"seq": q, "prev_hash": prev, "kind": "X", "body_json": body, "record_hash": h, "epoch": 1, "writer": "w"}, sort_keys=True, separators=(",", ":")).encode()); prev = h
    return out
CHAIN = _chain()
def ch(q): return CHAIN[q][0]
def head(seq, h, epoch=1): return json.dumps({"epoch": epoch, "hash": h, "seq": seq}, sort_keys=True, separators=(",", ":")).encode()
def rec(j, seq, h): return "SIMULATION/journal/%s/%020d/%s" % (j, seq, h)
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    return None
def img(seq=2, epoch=1):
    d = {"SIMULATION/head/J": head(seq, ch(seq) if seq else hh(0), epoch)}
    for q in range(1, seq + 1): d[rec("J", q, ch(q))] = CHAIN[q][1]
    return {"core": d, "rows": {"SIMULATION/artifact/a": b"x"}}
NS = "NS1"; ROLES = ("core", "rows")
def wit(i, prior=None, prior_bytes=None, **kw): return R.capture({n: (lambda n=n, i=i: dict(i[n])) for n in i}, witness_id="w%d" % (1 if prior is None else prior.cut_seq + 1), namespace=NS, prior=prior, prior_bytes=prior_bytes, **kw)
def opened(images, w, compose, readers, roles=ROLES, **kw):
    return O.open_replay(images, w, trusted_hash=w.witness_hash, latest_hash=w.witness_hash, expect_namespace=NS, compose=compose, readers_of=readers, expected_roles=roles, **kw)

class T(unittest.TestCase):
    def test_1_fresh_open_with_an_empty_composition_and_no_readers_is_held_not_a_bootstrap(self):
        empty = {"core": {}, "rows": {}}; pf = R.EmptyNamespaceProof(NS, ROLES, "pf-1")
        self.assertEqual(code(O.open_fresh, empty, roles=ROLES, empty_proof=pf, expect_namespace=NS, compose=lambda st: {}, readers_of=lambda w: {}, expected_roles=ROLES), "CAND_OPEN_ROLE_SET_DIFFERS_HELD")      # the Manager probe (R84 returned FRESH_BOOTSTRAP)
        self.assertEqual(code(O.open_fresh, empty, roles=ROLES, empty_proof=pf, expect_namespace=NS, compose=lambda st: {}, readers_of=lambda w: {}), "CAND_OPEN_ROLE_SET_NOT_SUPPLIED_HELD")
        ok = O.open_fresh(empty, roles=ROLES, empty_proof=pf, expect_namespace=NS, compose=lambda st: st, readers_of=lambda w: {n: (lambda n=n: w[n]) for n in w}, expected_roles=ROLES); self.assertEqual(ok.mode, R.FRESH)      # positive control
        self.assertEqual(code(O.open_fresh, empty, roles=ROLES, empty_proof=pf, expect_namespace=NS, compose=lambda st: st, readers_of=lambda w: {"core": lambda: w["core"]}, expected_roles=ROLES), "CAND_OPEN_ROLE_SET_DIFFERS_HELD")
    def test_2_arbitrary_head_rewrite_during_open_is_refused_epoch_only_change_is_legitimate(self):
        im = img(); w = wit(im)
        def mk(mut):
            def compose(st): mut(st); return st
            return compose, (lambda world: {n: (lambda n=n: world[n]) for n in world})
        for name, mut in (("broken bytes", lambda st: st["core"].__setitem__("SIMULATION/head/J", b"broken head")),
                          ("rollback", lambda st: st["core"].__setitem__("SIMULATION/head/J", head(1, ch(1)))),
                          ("fork", lambda st: st["core"].__setitem__("SIMULATION/head/J", head(2, hh(9)))),
                          ("advance without record", lambda st: st["core"].__setitem__("SIMULATION/head/J", head(3, ch(3)))),
                          ("epoch rollback", lambda st: st["core"].__setitem__("SIMULATION/head/J", head(2, ch(2), 0))),
                          ("deleted", lambda st: st["core"].pop("SIMULATION/head/J"))):
            c, r = mk(mut); self.assertEqual(code(opened, im, w, c, r), "CAND_OPEN_STORE_MUTATED_DURING_OPEN_HELD", name)
        c, r = mk(lambda st: st["core"].__setitem__("SIMULATION/head/J", head(2, ch(2), 2))); self.assertEqual(opened(im, w, c, r).mode, R.REPLAY)          # epoch rises (acquire_epoch): the ONLY legitimate open-time head change
        c, r = mk(lambda st: st["core"].__setitem__("SIMULATION/journal/J/00000000000000000003/" + ch(3), b"extra")); self.assertEqual(code(opened, im, w, c, r), "CAND_OPEN_STORE_MUTATED_DURING_OPEN_HELD")      # an unexpected NON-head write
    def test_3_capture_verifies_head_growth_from_journal_contents(self):
        a = img(1); w1 = wit(a); b = img(2)
        self.assertEqual(code(wit, b, w1), "CAND_RESTORE_CONTINUITY_BROKEN_HELD")                                                       # head changed, no prior bytes to verify
        self.assertEqual(wit(b, w1, a).cut_seq, 2)                                                                                      # legitimate growth: record 2 present, head names it, old record kept
        bad = copy.deepcopy(b); del bad["core"][rec("J", 2, ch(2))]; self.assertEqual(code(wit, bad, w1, a), "CAND_RESTORE_JOURNAL_CHAIN_INVALID_HELD")          # head names an absent record (R87: the chain walk, not the old continuity rule)
        bad = copy.deepcopy(b); bad["core"][rec("J", 2, hh(7))] = b"fork"; self.assertIsNone(code(wit, bad, w1, a))  # R87: a second object at a seq that is NOT on the accepted chain is an unreachable ORPHAN (evidence, no authority), not corruption; reachable corruption is test_r87_journal_chain
        bad = copy.deepcopy(img(3)); del bad["core"][rec("J", 2, ch(2))]; self.assertEqual(code(wit, bad, w1, a), "CAND_RESTORE_JOURNAL_CHAIN_INVALID_HELD")        # a gap
        w2 = wit(b, w1, a); self.assertEqual(code(wit, a, w2, b), "CAND_RESTORE_CONTINUITY_BROKEN_HELD")                                                       # rollback
        rb = copy.deepcopy(b); rb["core"]["SIMULATION/head/J"] = head(1, ch(1)); self.assertEqual(code(wit, rb, w2, b), "CAND_RESTORE_CONTINUITY_BROKEN_HELD")         # head alone rolled back, every record still present
        bad = copy.deepcopy(b); bad["core"]["SIMULATION/head/J"] = b"{"; self.assertEqual(code(wit, bad, w1, a), "CAND_RESTORE_JOURNAL_CHAIN_INVALID_HELD")
        bad = copy.deepcopy(b); del bad["core"]["SIMULATION/head/J"]; self.assertEqual(code(wit, bad, w1, a), "CAND_RESTORE_CONTINUITY_BROKEN_HELD")        # deletion
    def test_4_capture_enforces_the_exact_expected_role_set(self):
        a = img(1); self.assertEqual(wit(a, expected_roles=ROLES).cut_seq, 1)
        for roles in (("core",), ("core", "rows", "pins"), ("core", "other")): self.assertEqual(code(wit, a, expected_roles=roles), "CAND_RESTORE_ROLE_SET_DIFFERS_HELD", roles)
        self.assertEqual(code(wit, {"core": a["core"]}, expected_roles=ROLES), "CAND_RESTORE_ROLE_SET_DIFFERS_HELD")
    def test_5_open_role_set_must_equal_the_expected_set_and_the_witness(self):
        im = img(); w = wit(im); c = lambda st: st; r = lambda world: {n: (lambda n=n: world[n]) for n in world}
        for roles in (("core",), ("core", "rows", "pins"), ("rows", "other")): self.assertEqual(code(opened, im, w, c, r, roles=roles), "CAND_OPEN_ROLE_SET_DIFFERS_HELD", roles)
        self.assertEqual(code(opened, im, w, c, lambda world: {"core": lambda: world["core"]}), "CAND_OPEN_ROLE_SET_DIFFERS_HELD")
        self.assertEqual(code(O.open_replay, im, w, trusted_hash=w.witness_hash, latest_hash=w.witness_hash, expect_namespace="OTHER", compose=c, readers_of=r, expected_roles=ROLES), "CAND_RESTORE_FOREIGN_WITNESS_HELD")
    def test_6_operation_transition_must_yield_a_valid_record_pending_legs_cannot_be_marked_complete(self):
        o = {"op": "o", "key": "K", "binding_hash": "b", "row": "r", "kinds": ["FW", "ML"], "basis": "x", "complete": False, "legs": {"FW": {"state": "PENDING", "receipt": ""}, "ML": {"state": "PENDING", "receipt": ""}}}
        j = lambda x: json.dumps(x).encode(); n = copy.deepcopy(o); n["complete"] = True
        self.assertFalse(R.op_transition_ok(j(o), j(n)))                                                                                  # the Manager probe: ONLY complete False->True
        n = copy.deepcopy(o); n["legs"]["FW"] = {"state": "DONE", "receipt": "r1"}; self.assertFalse(R.op_transition_ok(j(o), j(n)))      # a terminal leg needs the complete 64-hex receipt identity
        n = copy.deepcopy(o); n["legs"]["FW"] = {"state": "NON_DELIVERY", "receipt": hh(1)}; self.assertFalse(R.op_transition_ok(j(o), j(n)))   # a denial names its type and reason
        n = copy.deepcopy(o); n["legs"]["FW"] = {"state": "NON_DELIVERY", "receipt": hh(1), "detail": {"code": "NON_DELIVERY", "reason": "x", "stored_type": "Binding"}}; self.assertTrue(R.op_transition_ok(j(o), j(n)))
        n["legs"]["ML"] = {"state": "DONE", "receipt": hh(2)}; self.assertFalse(R.op_transition_ok(j(o), j(n)))                          # both legs terminal but complete still False
        n["complete"] = True; self.assertTrue(R.op_transition_ok(j(o), j(n)))
        self.assertIsNone(SR.op_record_problem(n)); self.assertIsNotNone(SR.op_record_problem(o | {"complete": True}))
    def test_7_known_history_loss_stale_prefix_and_corrupt_or_missing_records_are_held(self):
        a = img(1); b = img(2); w1 = wit(a); w2 = wit(b, w1, a); c = lambda st: st; r = lambda world: {n: (lambda n=n: world[n]) for n in world}
        self.assertEqual(code(O.open_replay, a, w1, trusted_hash=w1.witness_hash, latest_hash=w2.witness_hash, expect_namespace=NS, compose=c, readers_of=r, expected_roles=ROLES), "CAND_RESTORE_CURRENTNESS_UNPROVEN_HELD")      # stale prefix: archival only
        lost = copy.deepcopy(b); del lost["core"][rec("J", 2, ch(2))]; self.assertEqual(code(opened, lost, w2, c, r), "CAND_RESTORE_IMAGE_BEHIND_WITNESS_HELD")
        bad = copy.deepcopy(b); bad["core"][rec("J", 1, ch(1))] = b"corrupt"; self.assertEqual(code(opened, bad, w2, c, r), "CAND_RESTORE_CONTENT_DIFFERS_HELD")
        self.assertEqual(code(O.open_replay, b, None, trusted_hash=None, latest_hash=None, expect_namespace=NS, compose=c, readers_of=r, expected_roles=ROLES), "CAND_RESTORE_WITNESS_MISSING_HELD")
        old_copy = copy.deepcopy(a); self.assertEqual(code(opened, old_copy, w2, c, r), "CAND_RESTORE_CONTENT_DIFFERS_HELD")          # an old copy under the new witness
    def test_8_simultaneous_capture_is_refused(self):
        a = img(1); box = {"d": a["core"]}
        def mutate(): box["d"] = dict(box["d"], **{"SIMULATION/artifact/z": b"late"})
        self.assertEqual(code(R.capture, {"core": lambda: dict(box["d"]), "rows": lambda: dict(a["rows"])}, witness_id="w", namespace=NS, between=mutate), "CAND_RESTORE_CAPTURE_MUTATED_HELD")
if __name__ == "__main__": unittest.main()
