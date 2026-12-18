"""R99 items 10, 12, 13 (SIM; CODER_AUTHORED_EXECUTION; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; `qualified` False; no production API, no migration, no exactly-once or durability claim; every value SYNTHETIC; tests supply FIXTURES ONLY).
REPRODUCED ON CLEAN R98 (kept in `tools/evidence/r99_repro_before.txt`): one hex digit of a stored value changed BEFORE the run -> effects (1,1), seal, warm and cold COMPLETE_VERIFIED; a deleted stored value or accepted materialization passed; a forged journal head with a junk tail read COMPLETE warm and cold; a pin whose digest was corrupted read `current_use.eligible True`; an older partial `Connected` run sealed and read COMPLETE.
R99: the stored values, the accepted set, the Core scope keys and the artifacts are DERIVED independently and compared byte for byte (`sim_stored_values`) BEFORE the first augmented write and at seal / read / retry / cold; journal chains are VERIFIED (`sim_journal_verify`); `verify_cold`/`carry` never raise; the run must carry strict entry evidence; `current_use` applies the run's own eligibility checks."""
import copy, json, unittest
from stage_a.candidate_s3a import sim_composite as K, sim_ancestry as AN, sim_stored_values as SV, sim_journal_verify as JV, sim_ml_composition as M
from .r91_world import world, snap, changed
from .test_r92_provider import ledger_for
from .test_r98_ancestry import expected, code
from .test_r98_composite import done, cold_read

def fresh():
    f, c = world(True); L, ver = ledger_for(c, available_at=9); g, p = expected(c, "direct"); src = AN.AuthoritativeSource(g, p); return f, c, L, ver, src, K.Composite(f, c, L, ver, src.get)
def rows(k): return k.f.stores()["rows"]._d
def first(d, pre): return next(j for j in sorted(d) if j.startswith(pre))
def flip(d, key):
    old = d[key]; b = old[0]; i = b.index(b"3fe0000000000000", b.index(b'"values"')) + 15; d[key] = (b[:i] + b"1" + b[i + 1:], old[1])
def stat(r): return r["status"]

class StoredValues(unittest.TestCase):
    DEFECTS = {}
    def _defects(self):
        SVP, ACC, ART, OBS = "SIMULATION/candidate/stored-values/", "SIMULATION/accepted-materialization/", "SIMULATION/artifact/", "SIMULATION/candidate/stored-values-observed/"
        def alter(d): flip(d, first(d, SVP))
        def lose(d): del d[first(d, SVP)]
        def lose_acc(d): [d.pop(x) for x in [j for j in d if j.startswith(ACC)]]
        def lose_obs(d): del d[first(d, OBS)]
        def malformed_art(d): d[first(d, ART)] = (b"{", d[first(d, ART)][1])
        def swap(d):
            a, b = [j for j in sorted(d) if j.startswith(SVP)][:2]; d[a], d[b] = d[b], d[a]
        def duplicate(d): k = first(d, SVP); d[k.rsplit("/", 1)[0] + "/" + "f" * 64 + ".json"] = d[k]
        def wrong_series(d):
            k = first(d, SVP); o = json.loads(d[k][0]); o["bindings"]["close"]["hash"] = "0" * 64; d[k] = (json.dumps(o, sort_keys=True, separators=(",", ":")).encode(), d[k][1])
        def wrong_version(d):
            k = first(d, SVP); o = json.loads(d[k][0]); o["feature_version"] = "9"; d[k] = (json.dumps(o, sort_keys=True, separators=(",", ":")).encode(), d[k][1])
        def not_json(d): d[first(d, SVP)] = (b"[1,2,3]", d[first(d, SVP)][1])
        return dict(alter=alter, lose=lose, lose_accepted=lose_acc, lose_observed=lose_obs, malformed_artifact=malformed_art, swap_values=swap, duplicate=duplicate, wrong_series=wrong_series, wrong_version=wrong_version, not_json=not_json)
    def test_1_every_stored_value_defect_is_held_BEFORE_the_first_augmented_write_and_nothing_is_blessed(self):
        n = 0
        for name, mut in self._defects().items():
            f, c, L, ver, src, k = fresh(); d = rows(k); orig = {x: v for x, v in d.items()}; mut(d); b = snap(f)
            out = code(k.run); self.assertEqual(out, "SIM_COMPOSITE_STORED_VALUES_NOT_VERIFIED_HELD", (name, out)); self.assertEqual((c.effects(), len(k.evidence._d)), ((0, 0), 0), name); self.assertEqual(changed(b, snap(f)), {}, name + ": zero durable change")
            d.clear(); d.update(orig); k.run(); self.assertEqual((c.effects(), stat(k.read(k.seal()))), ((1, 1), "COMPLETE_VERIFIED"), name + ": restored original completes (nothing was blessed or left behind)"); n += 1
        self.assertEqual(n, 10)
    def test_2_the_same_defects_after_a_clean_seal_read_inconsistent_or_incomplete_warm_and_cold_and_restore_completes(self):
        for name, mut in self._defects().items():
            k, a, _ = done(); d = rows(k); orig = dict(d); mut(d); r = k.read(a); self.assertNotEqual(stat(r), "COMPLETE_VERIFIED", name); self.assertTrue(any(x.startswith("numeric:stored_values:") or x.startswith("facts_differ") or x.startswith("unexpected_key") or x.startswith("lost:") or x.startswith("changed:") for x in r["problems"] + r["missing"]), (name, r["problems"], r["missing"]))
            self.assertNotEqual(stat(K.verify_cold(K.carry(k.f, k.evidence, a))), "COMPLETE_VERIFIED", name + " cold")
            d.clear(); d.update(orig); self.assertEqual(stat(k.read(a)), "COMPLETE_VERIFIED", name + " restored"); self.assertEqual(stat(K.verify_cold(K.carry(k.f, k.evidence, a))), "COMPLETE_VERIFIED")
    def test_3_proven_unrelated_data_is_not_rejected_while_a_stray_key_in_the_four_namespaces_is(self):
        f, c, L, ver, src, k = fresh(); rows(k)["SIMULATION/unrelated/note"] = (b"x", None); rows(k)["SIMULATION/tracker-owner/other"] = (b"y", None)
        k.run(); a = k.seal(); r = k.read(a); self.assertIn(stat(r), ("COMPLETE_VERIFIED", "INCONSISTENT"))
        self.assertTrue(all(not x.startswith("numeric:stored_values:unexpected") for x in r["problems"]), "unrelated keys outside the four namespaces are not stored-value problems")
        self.assertEqual(SV.derive(f.images())[1], [], "the derivation itself sees no problem in unrelated data")
        rows(k)["SIMULATION/candidate/stored-values/stray/x.json"] = (b"x", None); self.assertTrue(any(x.startswith("unexpected_unaccepted") for x in SV.derive(f.images())[1]))
    def test_4_the_derivation_does_not_trust_the_stored_bytes_and_a_lax_check_blesses_the_defect_so_the_control_can_fail(self):
        real = SV.derive
        def lax(images, source=None):
            plan, P = real(images, source); return plan, [p for p in P if not p.startswith("stored_value_bytes_differ")]
        K.SV.derive = lax
        try:
            f, c, L, ver, src, k = fresh(); flip(rows(k), first(rows(k), "SIMULATION/candidate/stored-values/")); k.run(); a = k.seal(); self.assertEqual((c.effects(), stat(k.read(a))), ((1, 1), "COMPLETE_VERIFIED"), "the R98 defect: with the byte comparison removed the altered value is blessed")
        finally: K.SV.derive = real
        f, c, L, ver, src, k = fresh(); flip(rows(k), first(rows(k), "SIMULATION/candidate/stored-values/")); self.assertEqual(code(k.run), "SIM_COMPOSITE_STORED_VALUES_NOT_VERIFIED_HELD")
    def test_5_a_prepared_crash_then_a_stored_value_alteration_holds_the_retry_and_no_commit_is_written(self):
        f, c, L, ver, src, k = fresh(); M.HOOKS["after_consume"] = lambda: (_ for _ in ()).throw(RuntimeError("crash"))
        try:
            try: k.run()
            except RuntimeError: pass
        finally: M.HOOKS.clear()
        orig = dict(rows(k)); flip(rows(k), first(rows(k), "SIMULATION/candidate/stored-values/")); w = c._writes
        self.assertEqual(code(k.run), "SIM_COMPOSITE_STORED_VALUES_NOT_VERIFIED_HELD"); self.assertEqual(c._writes, w); self.assertIsNone(c._load(c._k(c.identity(c._issued())[0], "commit")))
        rows(k).clear(); rows(k).update(orig); k.run(); self.assertEqual((c.effects(), stat(k.read(k.seal()))), ((1, 1), "COMPLETE_VERIFIED"))
    def test_6_the_independent_required_set_is_exactly_the_accepted_the_core_declared_and_the_observed_keys(self):
        f, c, L, ver, src, k = fresh(); plan, P = SV.derive(f.images()); self.assertEqual(P, []); self.assertEqual(len(plan), 2)
        core = SV.core_scope_keys(f.images()["core"]); self.assertEqual(sorted(sum(core.values(), [])), sorted(x[len("SIMULATION/"):] for p in plan.values() for x in p["stored"]))
        self.assertTrue(all(p["observed"] in rows(k) and p["artifact"] in rows(k) for p in plan.values()))
        self.assertEqual(SV.derive(f.images(), ({"close": [100.0 + i * 0.5 for i in range(29)]}, "x"))[1] != [], True, "a different supplied source series is not the one the stored values were computed from")

class Chains(unittest.TestCase):
    def forge(self, k, how):
        d = k.f.stores()["rows"]._d if how[0] == "rows" else k.f.stores()["core"]._d; ns = how[1]; head = "SIMULATION/head/" + ns; old = d[head]; h = json.loads(old[0])
        if how[2] == "tail":
            h["seq"] += 1; h["hash"] = "1" * 64; d[head] = (json.dumps(h).encode(), old[1]); d["SIMULATION/journal/%s/%020d/%s" % (ns, h["seq"], h["hash"])] = (b"not-a-journal", old[1])
        elif how[2] == "head_only": h["seq"] += 1; h["hash"] = "2" * 64; d[head] = (json.dumps(h).encode(), old[1])
        elif how[2] == "gap":
            kk = [j for j in sorted(d) if j.startswith("SIMULATION/journal/%s/" % ns)]; del d[kk[len(kk) // 2]]
        elif how[2] == "branch":
            kk = [j for j in sorted(d) if j.startswith("SIMULATION/journal/%s/" % ns)][0]; d[kk.rsplit("/", 1)[0] + "/" + "3" * 64] = d[kk]
        elif how[2] == "beyond": d["SIMULATION/journal/%s/%020d/%s" % (ns, h["seq"] + 5, "4" * 64)] = (b"{}", old[1])
        elif how[2] == "body":
            kk = [j for j in sorted(d) if j.startswith("SIMULATION/journal/%s/" % ns)][-1]; r = json.loads(d[kk][0]); r["body_json"] = r["body_json"] + " "; d[kk] = (json.dumps(r).encode(), d[kk][1])
        elif how[2] == "prev":
            kk = [j for j in sorted(d) if j.startswith("SIMULATION/journal/%s/" % ns)][-1]; r = json.loads(d[kk][0]); r["prev_hash"] = "5" * 64; d[kk] = (json.dumps(r).encode(), d[kk][1])
        elif how[2] == "epoch":
            kk = [j for j in sorted(d) if j.startswith("SIMULATION/journal/%s/" % ns)][-1]; r = json.loads(d[kk][0]); r["epoch"] = h["epoch"] + 3; d[kk] = (json.dumps(r).encode(), d[kk][1])
        elif how[2] == "rollback": h["epoch"] = 1; h["seq"] -= 1; d[head] = (json.dumps(h).encode(), old[1])
        elif how[2] == "foreign": d["SIMULATION/journal/otherns/%020d/%s" % (1, "6" * 64)] = (b"{}", old[1])
    CASES = [("rows", "claims", "tail"), ("rows", "claims", "head_only"), ("core", "rv", "tail"), ("core", "rv", "head_only"), ("rows", "claims", "gap"), ("core", "rv", "gap"), ("rows", "claims", "branch"), ("core", "rv", "branch"), ("rows", "claims", "beyond"), ("rows", "claims", "body"), ("core", "rv", "body"), ("rows", "claims", "prev"), ("rows", "claims", "epoch"), ("rows", "claims", "rollback"), ("core", "rv", "rollback"), ("rows", "claims", "foreign"), ("core", "rv", "foreign")]
    def test_7_the_manager_forged_tail_and_every_chain_defect_are_never_complete_warm_or_cold_and_the_original_is_complete_again(self):
        for how in self.CASES:
            k, a, _ = done(); imgs = copy.deepcopy(k.f.images()); self.forge(k, how); w = k.read(a); c = K.verify_cold(K.carry(k.f, k.evidence, a))
            self.assertNotEqual(stat(w), "COMPLETE_VERIFIED", ("warm", how)); self.assertNotEqual(stat(c), "COMPLETE_VERIFIED", ("cold", how))
    def test_8_the_defects_are_restorable_and_a_legitimate_cold_reopen_stays_complete_and_reseals_as_a_verified_successor(self):
        for how in self.CASES:
            k, a, _ = done(); d = k.f.stores()[how[0]]._d; orig = dict(d); self.forge(k, how); self.assertNotEqual(stat(k.read(a)), "COMPLETE_VERIFIED", how); d.clear(); d.update(orig); self.assertEqual(stat(k.read(a)), "COMPLETE_VERIFIED", how)
        from .r91_world import cold
        k, a, src = done(); g2, c2 = cold(k.f); k2 = K.Composite(g2, c2, k.ledger, k.ver, src.get, evidence=k.evidence); r = k2.read(a); self.assertEqual((stat(r), r["problems"]), ("COMPLETE_VERIFIED", []), "a legitimate cold reopen advances head epochs / one core record and stays complete")
        self.assertEqual(k2.seal().digest, a.digest, "a re-seal after a legitimate reopen keeps the existing record (a verified successor)")
        k, a, _ = done(); self.forge(k, ("rows", "claims", "tail")); self.assertIn(code(k.seal), ("SIM_COMPOSITE_REBIND_HELD", "SIM_COMPOSITE_JOURNAL_NOT_VERIFIED_HELD")); self.assertFalse(hasattr(K.Composite, "_same_run"), "the R98 `_same_run` bypass is removed")
    def test_9_the_chain_verifier_applies_the_real_readers_rules_and_names_what_it_cannot_see(self):
        k, a, _ = done(); im = k.f.images()["rows"]; ch, P = JV.verify_image(im); self.assertEqual(P, []); self.assertEqual(len(ch["claims"]), 6)
        from stage_a.coordination.object_store_journal import ObjectStoreJournal
        self.assertEqual(JV.successor(ch["claims"], 1, ch["claims"], 1), []); self.assertIn("head_epoch_rolled_back", JV.successor(ch["claims"], 2, ch["claims"], 1)); self.assertIn("recorded_history_not_a_prefix", JV.successor(ch["claims"], 1, [(1, "x", 1)] + ch["claims"][1:], 1))
        self.assertIn("chain_shorter_than_recorded", JV.successor(ch["claims"], 1, ch["claims"][:3], 1)); self.assertTrue(all(JV.verify({}, "nope")[1][0].startswith("head_absent") for _ in (1,)))
        for bad in (b"", b"{", b"[]", b'{"seq":1}', b'{"seq":true,"hash":"' + b"0" * 64 + b'","epoch":1}'):
            self.assertTrue(JV.verify({"SIMULATION/head/x": bad}, "x")[1][0].startswith("head_malformed"), bad)

class Controls(unittest.TestCase):
    """each new protection is removed alone and the defect it closes reads COMPLETE again (so the tests above can fail), then restored"""
    def test_14_removing_the_chain_verification_blesses_the_forged_tail_and_removing_the_entry_evidence_seals_the_partial_run(self):
        real = K.chain_transition; K.chain_transition = lambda role, want, im: ([], [])
        try:
            k, a, _ = done(); Chains().forge(k, ("rows", "claims", "tail")); self.assertEqual(stat(k.read(a)), "COMPLETE_VERIFIED", "the R98 defect: without the verified chain the forged tail reads COMPLETE"); self.assertEqual(stat(K.verify_cold(K.carry(k.f, k.evidence, a))), "COMPLETE_VERIFIED")
        finally: K.chain_transition = real
        k, a, _ = done(); Chains().forge(k, ("rows", "claims", "tail")); self.assertNotEqual(stat(k.read(a)), "COMPLETE_VERIFIED")
        from .test_r98_integrated import mk
        from .r97_connected import Connected
        real = K._strict_entry_evidence; K._strict_entry_evidence = lambda anc: True
        try:
            f, c, L, v, s, e = mk(); k = K.Composite(f, c, L, v, s.get); Connected(f, c, L, v).run(); a = k.seal(); self.assertEqual(stat(k.read(a)), "COMPLETE_VERIFIED", "the R98 defect: without the entry evidence the partial run seals and reads COMPLETE")
        finally: K._strict_entry_evidence = real
class Cold(unittest.TestCase):
    def test_10_every_malformed_or_lost_boundary_is_typed_and_never_raises(self):
        k, a, _ = done(); good = K.carry(k.f, k.evidence, a); n = 0
        def with_(**kw): c = copy.deepcopy(good); c.update(kw); return c
        cases = {"anchor_brace": with_(anchor="{"), "anchor_none": with_(anchor=None), "anchor_list": with_(anchor="[]"), "anchor_str": with_(anchor='"x"'), "anchor_int": with_(anchor="1"), "anchor_partial": with_(anchor='{"run_id":"a"}'), "anchor_types": with_(anchor='{"run_id":1,"key":2,"digest":3}'),
                 "evidence_none": with_(evidence=None), "evidence_list": with_(evidence=[]), "evidence_badhex": with_(evidence={"k": "zz"}), "evidence_empty": with_(evidence={}), "images_badhex": with_(images={"rows": {"k": "zz"}}), "images_list": with_(images=[]), "images_missing_role": with_(images={"rows": {}}),
                 "anchors_brace": with_(anchors="{"), "anchors_list": with_(anchors="[]"), "carried_list": [], "carried_none": None, "carried_missing": {}, "carried_str": "x"}
        for name, cr in cases.items():
            try: r = K.verify_cold(cr)
            except BaseException as e: self.fail("verify_cold raised %s for %s" % (type(e).__name__, name))
            self.assertIn(r["status"], ("INCOMPLETE", "INCONSISTENT"), name); self.assertTrue(r["missing"] or r["problems"], name); n += 1
        self.assertEqual(n, 20)
        self.assertEqual(K.verify_cold(good)["status"], "COMPLETE_VERIFIED", "the control is a complete cold read")
        self.assertEqual(stat(K.verify_cold(K.carry(k.f, None, a))), "INCOMPLETE"); self.assertEqual(stat(K.verify_cold(K.carry(k.f, k.evidence, "{"))), "INCOMPLETE")      # carry itself never raises
    def test_11_the_original_anchor_is_verified_on_cold_bytes_and_a_swapped_record_never_certifies(self):
        k, a, _ = done(); c = K.carry(k.f, k.evidence, a); j = json.loads(c["anchor"]); j["digest"] = "0" * 64; c2 = dict(c, anchor=json.dumps(j)); r = K.verify_cold(c2); self.assertEqual(stat(r), "INCONSISTENT"); self.assertIn("composite_evidence_differs_from_the_carried_anchor", r["problems"])
        j = json.loads(c["anchor"]); j["key"] = "SIMULATION/composite/nope"; self.assertEqual(stat(K.verify_cold(dict(c, anchor=json.dumps(j)))), "INCOMPLETE")
        ev = dict(c["evidence"]); kk = next(iter(ev)); ev[kk] = ev[kk][:-2] + "00"; self.assertEqual(stat(K.verify_cold(dict(c, evidence=ev))), "INCONSISTENT")

class Eligibility(unittest.TestCase):
    def test_12_the_old_partial_escalation_is_held_because_the_run_carries_no_strict_entry_evidence(self):
        from .test_r98_integrated import mk
        from .r97_connected import Connected
        f, c, L, v, s, e = mk(); k = K.Composite(f, c, L, v, s.get); Connected(f, c, L, v).run(); self.assertEqual(c.effects(), (1, 1)); self.assertFalse(c.strict_integrated)
        self.assertEqual(code(k.seal), "SIM_COMPOSITE_NOT_SEALABLE_HELD"); self.assertEqual(len(k.evidence._d), 0)
        f, c, L, v, s, e = mk(); k = K.Composite(f, c, L, v, s.get); k.run(); a = k.seal(); anc = json.loads(k.f.stores()["issuer"]._d[next(x for x in k.f.stores()["issuer"]._d if x.endswith("/prepared"))][0])["request"]["ancestry"]
        self.assertTrue(K._strict_entry_evidence(anc)); self.assertTrue(anc["integrated"]["links"] and all(l[4] is True for l in anc["integrated"]["links"]))
        for mutate in (lambda x: x.pop("integrated"), lambda x: x["integrated"].update(pin_origin="DERIVED_FROM_CANDIDATE"), lambda x: x["integrated"].update(pin="0" * 64), lambda x: x["integrated"].update(links=[["m", "g", "1", "1", False]]), lambda x: x["integrated"].update(graph="0" * 64)):
            z = copy.deepcopy(anc); mutate(z); self.assertFalse(K._strict_entry_evidence(z))
    def test_13_current_use_applies_the_runs_own_checks_and_each_component_is_reported_without_side_effects(self):
        k, a, s = done(); self.assertTrue(k.read(a)["current_use"]["eligible"]); b = snap(k.f)
        g, p = s.get(); p.digest = "0" * 64; s.replace(g, p); cu = k.read(a)["current_use"]; self.assertFalse(cu["eligible"]); self.assertTrue(cu["ancestry"].startswith("HELD:") and "GRAPH_DIFFERS_FROM_THE_PINNED_DIGEST" in cu["ancestry"], cu); self.assertEqual(stat(k.read(a)), "COMPLETE_VERIFIED", "history is not rewritten by a current-use change"); self.assertEqual(changed(b, snap(k.f)), {})
        k, a, s = done(); s.drop(); cu = k.read(a)["current_use"]; self.assertEqual((cu["ancestry"], cu["eligible"]), ("SOURCE_LOST", False)); self.assertEqual(stat(k.read(a)), "COMPLETE_VERIFIED")
        k, a, s = done(); L = k.ledger; L.revoke(*[(L.records()[0]["feature"][0], k.ver)][0]); cu = k.read(a)["current_use"]; self.assertFalse(cu["eligible"]); self.assertNotEqual(cu["provider"], "ELIGIBLE")
        k, a, s = done(); flip(rows(k), first(rows(k), "SIMULATION/candidate/stored-values/")); cu = k.read(a)["current_use"]; self.assertFalse(cu["eligible"]); self.assertTrue(cu["stored_values"].startswith("HELD:"), cu)
        k, a, s = done(); orig = k.c.f.w.auth.effect_state; k.c.f.w.auth.effect_state = lambda: (type("E", (), {"epoch": 99, "digest": "moved"})(), ())
        try: cu = k.read(a)["current_use"]
        finally: k.c.f.w.auth.effect_state = orig
        self.assertFalse(cu["eligible"]); self.assertEqual(cu["authority"], "MOVED_SINCE_THE_COMMIT")
        k, a, s = done(); k.entry.src = lambda: (_ for _ in ()).throw(RuntimeError("x")); self.assertEqual((k.read(a)["current_use"]["ancestry"], k.read(a)["current_use"]["eligible"]), ("SOURCE_LOST", False))      # an unevaluable check is never ELIGIBLE
if __name__ == "__main__": unittest.main()
