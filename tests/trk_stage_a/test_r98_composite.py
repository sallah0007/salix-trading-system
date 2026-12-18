"""R98 items 13 + 14 (SIM; CODER_AUTHORED_EXECUTION; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; `qualified` False; no production API, no migration, no exactly-once or durability claim; every value SYNTHETIC).
Item 13: the composite is bound to ONE world, one run and the trusted history, persisted as isolated SIM evidence pinned by an independent carried anchor, and reconstructed cold in a FRESH PROCESS from carried bytes only. Item 14: every required key of every role, found by SEMANTIC class, is fault-injected (loss, truncation, swap, recomputed foreign digest, rollback, mixed generations, interrupted writes, ack loss, concurrent writers, replay) warm and cold; a read never raises on a partial loss and FW-only / local success is never reported as joint completion."""
import copy, hashlib, json, os, subprocess, sys, tempfile, threading, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_composite as K, sim_ancestry as AN, sim_feed as F, sim_ml_composition as M, sim_learned as LN
from .r91_world import world, cold, snap, changed
from .test_r92_provider import ledger_for
from .test_r98_ancestry import expected, code
def done(n=1):
    f, c = world(True); L, ver = ledger_for(c, available_at=9); g, p = expected(c, "direct"); src = AN.AuthoritativeSource(g, p); k = K.Composite(f, c, L, ver, src.get); k.run(); return k, k.seal(), src
def cls_of(role, key):
    """SEMANTIC class of a key (never an assumed hash)"""
    for pre, n in (("SIMULATION/accepted-materialization/", "accepted_materialization"), ("SIMULATION/artifact/", "artifact"), ("SIMULATION/candidate/stored-values-observed/", "stored_values_observed"), ("SIMULATION/candidate/stored-values/", "stored_values"), ("SIMULATION/head/", "head"), ("SIMULATION/journal/", "journal"), ("SIMULATION/pending-row", "pending_row"), ("SIMULATION/upstream-basis/", "upstream_basis")):
        if key.startswith(pre): return role + ":" + n
    return role + ":other"
def cold_read(k, a, mutate=None):
    im = copy.deepcopy(k.f.images())
    if mutate: mutate(im)
    try: g = F.Feed.compose(im, k.f.anchors); c = M.SimFwMlConsume(g)
    except Exception as e: return "HELD:" + type(e).__name__, None      # a partial / foreign image set is refused at reconstruction with a TYPED error (Refusal / IntegrityFailure), which is a hold, never COMPLETE
    r = K.read_record(g, c, k.evidence, a); return r["status"], r
def warm_read(k, a, role, key, how):
    d = k.f.stores()[role]._d; old = d.get(key)
    try:
        if how == "loss": del d[key]
        else: d[key] = (old[0][: max(1, len(old[0]) // 2)],) + tuple(old[1:])
        return k.read(a)
    finally: d[key] = old
class World(unittest.TestCase):
    def test_1_a_run_seals_one_record_and_the_tiers_are_reported_apart(self):
        k, a, _ = done(); r = k.read(a); self.assertEqual((r["status"], r["missing"], r["problems"], r["label"]), ("COMPLETE_VERIFIED", [], [], K.LABEL)); self.assertEqual(r["tiers"], {"fw_only": "COMPLETE_VERIFIED", "augmented_local": "VERIFIED"})
        self.assertEqual(len(k.evidence._d), 1); self.assertIn("eligible", r["current_use"]); self.assertEqual(k.read(None)["status"], "INCOMPLETE")      # no carried anchor: nothing certifies itself
    def test_2_the_manager_reproductions_cross_world_pairs_are_refused_before_any_write_and_on_every_later_call(self):
        x, ax, sx = done(); y, ay, sy = done(); ex, ey = x.c.effects(), y.c.effects()
        for name, a_f, a_c, a_L, a_v in (("z", y.f, x.c, x.ledger, x.ver), ("mix", y.f, x.c, y.ledger, y.ver)):
            out = code(K.Composite, a_f, a_c, a_L, a_v, sx.get); self.assertEqual(out, "SIM_COMPOSITE_CROSS_WORLD_HELD", name)
        f2, c2 = world(True); L2, v2 = ledger_for(c2, available_at=9); g, p = expected(c2, "direct"); s2 = AN.AuthoritativeSource(g, p); k2 = K.Composite(f2, c2, L2, v2, s2.get)      # a valid composite whose parts are swapped AFTER construction
        k2.c = x.c; self.assertEqual(code(k2.run), "SIM_COMPOSITE_CROSS_WORLD_HELD"); self.assertEqual(code(k2.seal), "SIM_COMPOSITE_CROSS_WORLD_HELD"); r = k2.read(ax); self.assertEqual((r["status"], r["problems"]), ("INCONSISTENT", ["CONSUME_NOT_BUILT_OVER_THIS_FEED"]))
        self.assertEqual((x.c.effects(), y.c.effects(), c2.effects()), (ex, ey, (0, 0))); self.assertEqual(x.read(ax)["status"], "COMPLETE_VERIFIED")
        k2.c = c2; r = K.read_record(y.f, y.c, x.evidence, ax); self.assertNotEqual(r["status"], "COMPLETE_VERIFIED")      # another world's anchor + evidence never certify this world
    def test_3_a_replay_reseals_the_identical_record_and_a_different_record_for_the_same_run_is_never_silently_rebound(self):
        k, a, _ = done(); k.run(); a2 = k.seal(); self.assertEqual((a2.to_json(), k.c.effects(), len(k.evidence._d)), (a.to_json(), (1, 1), 1))
        key = a.key; rec = json.loads(k.evidence.get(key)[0]); rec["facts"]["commit"] = "0" * 64; k.evidence._d[key] = (json.dumps(rec, sort_keys=True).encode("utf-8"),) + tuple(k.evidence._d[key][1:])
        self.assertEqual(code(k.seal), "SIM_COMPOSITE_REBIND_HELD"); self.assertEqual(k.read(a)["status"], "INCONSISTENT")      # the stored record no longer matches the carried anchor
    def test_4_the_anchor_is_independent_the_evidence_alone_or_a_swapped_evidence_never_completes(self):
        k, a, _ = done(); other, ao, _ = done(); r = K.read_record(k.f, k.c, other.evidence, a); self.assertIn(r["status"], ("INCOMPLETE", "INCONSISTENT")); self.assertNotEqual(r["status"], "COMPLETE_VERIFIED")
        forged = K.CompositeAnchor(a.run_id, a.key, "0" * 64); r = k.read(forged); self.assertEqual((r["status"], r["problems"]), ("INCONSISTENT", ["composite_evidence_differs_from_the_carried_anchor"]))
        empty = K.Composite(k.f, k.c, k.ledger, k.ver, k.src); r = empty.read(a); self.assertEqual((r["status"], r["missing"]), ("INCOMPLETE", ["composite_evidence_absent"]))
    def test_5_a_legitimate_cold_reopen_changes_only_the_expected_keys_and_stays_complete(self):
        k, a, _ = done(); g, c2 = cold(k.f); d = changed(k.f.images(), g.images()); self.assertEqual({r: sorted({cls_of(r, x) for x in ks}) for r, ks in d.items()}, {"rows": ["rows:head"], "core": ["core:head", "core:journal"]}); self.assertEqual((len(d["rows"]), len(d["core"])), (4, 2))
        r = K.read_record(g, c2, k.evidence, a); self.assertEqual((r["status"], r["missing"], r["problems"]), ("COMPLETE_VERIFIED", [], []))
    def test_6_fresh_process_cold_reconstruction_from_carried_bytes_only(self):
        k, a, _ = done(); car = K.carry(k.f, k.evidence, a); tmp = tempfile.mkdtemp(prefix="r98-carry-"); path = os.path.join(tmp, "carry.json"); json.dump(car, open(path, "w"))
        root = os.getcwd(); prog = "import sys, json\nsys.path.insert(0, %r)\nfrom stage_a.candidate_s3a import sim_composite as K\nr = K.verify_cold(json.load(open(sys.argv[1])))\nprint('COLD', r['status'], r['missing'], r['problems'])\n" % root
        def run(p): q = subprocess.run([sys.executable, "-B", "-I", "-c", prog, p], capture_output=True, text=True, cwd=tmp); return q.stdout.strip().splitlines()[-1] if q.returncode == 0 and q.stdout.strip() else "RC%d:%s" % (q.returncode, q.stderr.strip()[-200:])
        self.assertEqual(run(path), "COLD COMPLETE_VERIFIED [] []")
        lost = copy.deepcopy(car); role, key = "rows", next(x for x in lost["images"]["rows"] if x.startswith("SIMULATION/accepted-materialization/")); del lost["images"][role][key]; p2 = os.path.join(tmp, "lost.json"); json.dump(lost, open(p2, "w")); self.assertNotIn("COMPLETE_VERIFIED", run(p2))
        noev = copy.deepcopy(car); noev["evidence"] = {}; p3 = os.path.join(tmp, "noev.json"); json.dump(noev, open(p3, "w")); self.assertEqual(run(p3), "COLD INCOMPLETE ['composite_evidence_absent'] []")
class Faults(unittest.TestCase):
    """item 14: every key of every role, by semantic class, in the WARM and the COLD read; the harness has a passing control"""
    @classmethod
    def setUpClass(cls): cls.k, cls.a, _ = done()
    def test_1_control_the_unmutated_cold_read_is_complete(self): self.assertEqual(cold_read(self.k, self.a)[0], "COMPLETE_VERIFIED")
    def test_2_loss_of_any_single_key_in_any_role_is_never_complete_warm_or_cold_and_never_raises(self):
        seen = set()
        for role, im in self.k.f.images().items():
            for key in sorted(im):
                st, r = cold_read(self.k, self.a, lambda m, role=role, key=key: m[role].pop(key)); self.assertNotEqual(st, "COMPLETE_VERIFIED", (role, key)); seen.add(cls_of(role, key))
                w = warm_read(self.k, self.a, role, key, "loss"); self.assertNotEqual(w["status"], "COMPLETE_VERIFIED", (role, key))
        for need in ("rows:accepted_materialization", "rows:artifact", "core:head", "core:journal", "rows:head", "rows:stored_values"): self.assertIn(need, seen)      # the Manager's semantic keys were all exercised
    def test_3_truncation_of_any_single_key_is_never_complete_warm_or_cold(self):
        for role, im in self.k.f.images().items():
            for key in sorted(im):
                st, _ = cold_read(self.k, self.a, lambda m, role=role, key=key: m[role].__setitem__(key, m[role][key][: max(0, len(m[role][key]) // 2)])); self.assertNotEqual(st, "COMPLETE_VERIFIED", (role, key))
                if len(im[key]) > 1: self.assertNotEqual(warm_read(self.k, self.a, role, key, "trunc")["status"], "COMPLETE_VERIFIED", (role, key))
    def test_4_swapping_two_values_inside_a_role_is_never_complete(self):
        for role, im in self.k.f.images().items():
            keys = sorted(im)
            for i in range(0, len(keys) - 1):
                a_, b_ = keys[i], keys[i + 1]
                if im[a_] == im[b_]: continue
                st, _ = cold_read(self.k, self.a, lambda m, role=role, a_=a_, b_=b_: m[role].update({a_: im[b_], b_: im[a_]})); self.assertNotEqual(st, "COMPLETE_VERIFIED", (role, a_, b_))
    def test_5_a_recomputed_foreign_digest_the_content_replaced_and_its_key_renamed_to_its_own_hash_is_never_complete(self):
        im = self.k.f.images()
        for role in ("rows", "core", "issuer", "derived", "ledger", "outcomes", "audit", "authority"):
            for key in sorted(im[role]):
                tail = key.rsplit("/", 1)[1]
                if len(tail) != 64 or not all(ch in "0123456789abcdef" for ch in tail): continue
                def mut(m, role=role, key=key, tail=tail):
                    new = m[role].pop(key) + b" "; m[role][key[: -64] + hashlib.sha256(new).hexdigest()] = new
                self.assertNotEqual(cold_read(self.k, self.a, mut)[0], "COMPLETE_VERIFIED", (role, key))
    def test_6_rollback_and_mixed_store_generations_of_each_role_are_never_complete(self):
        f, c = world(True); pre = copy.deepcopy(f.images()); L, ver = ledger_for(c, available_at=9); g, p = expected(c, "direct"); k = K.Composite(f, c, L, ver, AN.AuthoritativeSource(g, p).get); k.run(); a = k.seal(); post = f.images(); moved = [r for r in post if pre[r] != post[r]]
        self.assertTrue(moved); self.assertIn("issuer", moved)
        for r in moved: self.assertNotEqual(cold_read(k, a, lambda m, r=r: m.__setitem__(r, copy.deepcopy(pre[r])))[0], "COMPLETE_VERIFIED", r)      # that role from the earlier generation, the others current
        self.assertNotEqual(cold_read(k, a, lambda m: m.update(copy.deepcopy(pre)))[0], "COMPLETE_VERIFIED")      # every role rolled back
        self.assertNotEqual(cold_read(k, a, lambda m: m["core"].__setitem__("SIMULATION/head/rv", b'{"epoch":1,"hash":"' + b"0" * 64 + b'","seq":1}'))[0], "COMPLETE_VERIFIED")      # a rolled-back / foreign head
    def test_7_interrupted_writes_and_ack_loss_resume_on_the_same_image_with_no_duplicate_effect(self):
        for hook in ("after_consume", "after_commit"):
            f, c = world(True); L, ver = ledger_for(c, available_at=9); g, p = expected(c, "direct"); k = K.Composite(f, c, L, ver, AN.AuthoritativeSource(g, p).get)
            M.HOOKS[hook] = lambda: (_ for _ in ()).throw(RuntimeError("crash or lost ack"))
            try:
                try: k.run()
                except RuntimeError: pass
            finally: M.HOOKS.clear()
            self.assertEqual(len(k.evidence._d), 0, hook); self.assertEqual(k.read(None)["status"], "INCOMPLETE", hook)      # never sealed
            k.run(); a = k.seal(); self.assertEqual((k.c.effects(), len(k.evidence._d), k.read(a)["status"]), ((1, 1), 1, "COMPLETE_VERIFIED"), hook); k.run(); self.assertEqual(k.c.effects(), (1, 1), hook)
    def test_8_concurrent_writers_produce_one_effect_and_one_identical_record(self):
        f, c = world(True); L, ver = ledger_for(c, available_at=9); g, p = expected(c, "direct"); src = AN.AuthoritativeSource(g, p); k = K.Composite(f, c, L, ver, src.get); out = []
        def w():
            try: k.run(); out.append("OK")
            except Refusal as e: out.append(e.code)
        ts = [threading.Thread(target=w) for _ in range(3)]; [t.start() for t in ts]; [t.join() for t in ts]
        self.assertEqual(c.effects(), (1, 1), out); self.assertEqual(len(k.evidence._d), 1, out); self.assertTrue(all(o == "OK" or o.startswith("SIM_") for o in out), out); a = k.seal(); self.assertEqual(k.read(a)["status"], "COMPLETE_VERIFIED")
    def test_9_fw_only_and_local_success_are_never_joint_completion_or_current_use(self):
        f, c = world(True); r = K.read_record(f, c, K.InMemoryObjectStore(), None); self.assertEqual((r["tiers"]["fw_only"], r["status"]), ("COMPLETE_VERIFIED", "INCOMPLETE")); self.assertIn("composite_anchor_not_carried", r["missing"])      # the FW leg alone is complete; the joint is not
        k, a, src = done(); src.drop(); r = k.read(a); self.assertEqual(r["status"], "COMPLETE_VERIFIED"); self.assertFalse(r["current_use"]["eligible"]); self.assertEqual(r["current_use"]["ancestry"], "SOURCE_LOST")      # history complete, current use NOT permitted
    def test_10_the_check_can_fail_a_composite_that_binds_nothing_would_read_complete_after_a_loss(self):
        keep = K._check; K._check = lambda f, c, rec, images: ([], [])      # DELIBERATE BREAK: no history / facts binding
        try: st, _ = cold_read(self.k, self.a, lambda m: m["rows"].pop(next(x for x in m["rows"] if x.startswith("SIMULATION/artifact/"))))
        finally: K._check = keep
        self.assertEqual(st, "COMPLETE_VERIFIED", "without the binding the loss of an artifact reads COMPLETE (the R97 defect), so the tests above can fail")
class Numeric(unittest.TestCase):
    """item 8 wired into the connected path: numeric success is credited only when every materialised program verifies on every path against the independent reference"""
    def test_1_a_numeric_mismatch_holds_the_seal_before_any_record_and_reads_inconsistent_after(self):
        # R99 EDIT (documented in the R99 closeout): R98 held the numeric mismatch at the SEAL, after the augmented effect already existed ((1,1)). R99 item 10 derives and checks the stored values BEFORE the first augmented write, so the same injected mismatch is now held in the PREFLIGHT with ZERO augmented effects ((0,0)); the after-effect seal hold is kept and asserted below by breaking the check between the run and the seal.
        f, c = world(True); L, ver = ledger_for(c, available_at=9); g, p = expected(c, "direct"); k = K.Composite(f, c, L, ver, AN.AuthoritativeSource(g, p).get); keep = K.NUM.check
        K.NUM.check = lambda mf, series, **kw: {"status": K.NUM.MISMATCH, "prefix": 30, "paths": {"batch": (3, 1.0, 2.0)}}
        try: out = code(k.run); self.assertEqual(out, "SIM_COMPOSITE_STORED_VALUES_NOT_VERIFIED_HELD"); self.assertEqual((len(k.evidence._d), c.effects()), (0, (0, 0))); self.assertEqual(k.read(None)["status"], "INCOMPLETE")      # R99: no augmented effect exists, no numeric success or joint record is credited
        finally: K.NUM.check = keep
        k.entry.run(); self.assertEqual(c.effects(), (1, 1))      # the effect through the entry alone (no seal)
        K.NUM.check = lambda mf, series, **kw: {"status": K.NUM.MISMATCH, "prefix": 30, "paths": {"batch": (3, 1.0, 2.0)}}
        try: self.assertEqual(code(k.seal), "SIM_COMPOSITE_NUMERIC_NOT_VERIFIED_HELD"); self.assertEqual(len(k.evidence._d), 0)      # the R98 seal-time hold, after the effect
        finally: K.NUM.check = keep
        a = k.seal(); self.assertEqual(k.read(a)["status"], "COMPLETE_VERIFIED"); K.NUM.check = lambda mf, series, **kw: {"status": K.NUM.NO_ORACLE, "prefix": 0, "paths": {}}
        try: r = k.read(a); self.assertEqual(r["status"], "INCONSISTENT"); self.assertTrue(any(x.startswith("numeric:NUMERIC_NOT_VERIFIED") for x in r["problems"]), r["problems"])      # re-verified on every read
        finally: K.NUM.check = keep
    def test_2_the_bound_series_and_the_programs_are_checked_for_real_values_on_all_four_paths(self):
        k, a, _ = done(); n = k.read(a); self.assertEqual(n["status"], "COMPLETE_VERIFIED"); out, P = K.numeric_leg(k.f.images()); self.assertEqual((P, sorted(out)), ([], ["learned_r91", "mom3"])); self.assertTrue(all(v == [K.NUM.VERIFIED, 30] for v in out.values()))
        self.assertEqual(K.NUM.PATHS, ("batch", "lazy", "incremental", "retry")); self.assertFalse(K.NUM.GOVERNED_GENERAL_POSITIVE_ORACLE)      # bounded SIM comparison only: no governed general oracle is claimed
class Trace(unittest.TestCase):
    """the connected and standalone chains asserted by EXACT caller -> callee edges and by the actual store effects (not an OR over names)"""
    def edges(self, kind):
        import csv; rows = list(csv.reader(open(os.path.join("tools", "evidence", "r98_%s_trace.tsv" % kind)), delimiter="\t"))[1:]; return {(a, b) for a, b, _ in rows}
    def test_1_connected_chain_raw_to_real_callers_to_the_final_receipt(self):
        e = self.edges("connected")
        for edge in (("candidate_s3a.sim_composite:run", "candidate_s3a.sim_integrated:run"), ("candidate_s3a.sim_integrated:run", "candidate_s3a.sim_ml_composition:consume"), ("candidate_s3a.sim_ml_composition:consume", "candidate_s3a.sim_ml_composition:_stage"), ("candidate_s3a.sim_ml_composition:_stage", "candidate_s3a.sim_ml_composition:_consume_effect"),
                     ("candidate_s3a.sim_ml_composition:_consume_effect", "ml.consumer_path:consume"), ("ml.consumer_path:consume", "ml.receiver:build_row"), ("tracker.composition:deliver", "fw.receiver:receive_verified"), ("tracker.composition:deliver_ml", "ml.receiver:build_row"), ("candidate_s3a.sim_ml_composition:consume", "candidate_s3a.sim_ml_composition:_issued")): self.assertIn(edge, e, edge)
    def test_2_the_standalone_chain_has_its_own_caller_and_never_touches_fw_or_the_composition(self):
        e = self.edges("standalone"); self.assertIn(("candidate_s3a.sim_ml_standalone:consume", "candidate_s3a.sim_ml_standalone:_consume"), e); self.assertIn(("candidate_s3a.sim_ml_standalone:_consume", "ml.consumer_path:consume"), e); self.assertIn(("ml.consumer_path:consume", "ml.receiver:build_row"), e)
        self.assertFalse([x for x in e if any(m in x[0] + x[1] for m in ("fw.receiver", "sim_ml_composition", "sim_integrated", "sim_composite", "sim_feed"))])
    def test_3_the_final_effects_are_actual_store_writes_at_the_expected_semantic_keys(self):
        f, c = world(True); b = snap(f); L, ver = ledger_for(c, available_at=9); g, p = expected(c, "direct"); k = K.Composite(f, c, L, ver, AN.AuthoritativeSource(g, p).get); k.run(); d = changed(b, snap(f)); iss = {x.rsplit("/", 1)[1] for x in d.get("issuer", [])}
        self.assertTrue({"prepared", "commit"} <= iss, iss); self.assertTrue(all(x.startswith("SIMULATION/fwml/") or "/" in x for x in d["issuer"])); self.assertEqual(set(d) - {"issuer", "authority", "audit", "ledger"}, set(), d.keys())      # the augmented leg writes the issuer receipt (and bookkeeping roles), never rows / core
        im = f.images(); self.assertTrue(any(x.startswith("SIMULATION/accepted-materialization/") for x in im["rows"]) and im["outcomes"])      # the FW leg's own final effects were already durable (rows, outcomes) before the augmented leg
if __name__ == "__main__": unittest.main()
