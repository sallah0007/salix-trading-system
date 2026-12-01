"""R56 B17: OPTIONAL SUPPLIED actual-run composer/evaluator provenance (Blueprint p9566 = UFV2 p162, carried by V3 p106/V4 p49) on the EXISTING VerificationResult -> TrackerPipeline -> publication route, plus the source-defined INDEPENDENCE relation (UFV4 p70/p71) as a second OPTIONAL SUPPLIED readback.
NOT attestation: opaque strings, NO equality/inequality between the two code identities, no canonical layout/codec/hash rule/currentness; real attestation, source-owner principal and environment INSTANCES stay HELD. Evidence layout under run-provenance/ is a labelled SUPPLIED representation, not a wire format."""
import json, unittest
from stage_a.errors import Refusal
from stage_a.tracker.quant_intake_adapter import admit
from stage_a.tracker import run_provenance as RP, publication
from tests.trk_stage_a.fixtures import package, momentum_manifest, SIM_CONF, Rig, qualified_journal_from_simulated
PROV = dict(composer_code_sha="a" * 40, composer_environment="ENV-COMPOSER-OPAQUE", evaluator_code_sha="b" * 40, evaluator_environment="ENV-EVALUATOR-OPAQUE")
SAME = dict(PROV, evaluator_code_sha="a" * 40)                                     # the SAME repository/build SHA: separate implementations may live there
def run(src, indep=None, **kw):
    rig = Rig(); p = package(momentum_manifest(), **kw); rig.issue(p)
    if src != "LEGACY": rig.pipe._provenance_source = src
    if indep is not None: rig.pipe._independence_source = indep
    o = rig.pipe.run(p); ns = admit(p, accepted_fit_generations={}, conformance=SIM_CONF).feature_key.namespace()
    return o, rig, rig.journals.journal(ns).head().seq
genuine = lambda s: dict(s, **PROV)
same = lambda s: dict(s, **SAME)
ind = lambda **o: (lambda a: dict(a, evaluator_implementation_independent=True, builder_core_routines_reused=False, **o))      # echoes subject + BOTH identities (what the source must bind)
class Provenance(unittest.TestCase):
    def test_a_record_echoing_THIS_run_is_accepted_read_once_stored_and_legacy_without_a_source_is_unchanged(self):
        seen = []; o, rig, h = run(lambda s: seen.append(dict(s)) or genuine(s)); self.assertTrue(o.accepted_ok, o.failures); self.assertEqual(h, 1); self.assertEqual(len(seen), 1); s = seen[0]
        self.assertEqual((s["verification_hash"], s["materialization_hash"], s["manifest_hash"]), (o.verification.result_hash, o.materialization["materialization_hash"], o.materialization["manifest_hash"]))      # read ONCE, naming the ACTUAL run
        ev = RP.read_evidence(rig.store, rig.journals.journal("XAUUSD/H4/mom3").read_from(1)[0].body()); self.assertEqual(ev["provenance"], PROV); self.assertIsNone(ev["independence"])                           # the SAME accepted run's evidence reads back
        l, lrig, _ = run("LEGACY"); self.assertTrue(l.accepted_ok); self.assertIsNone(lrig.store.get(RP.evidence_key(l.verification.result_hash)))                                                                  # legacy: nothing stored
    def test_NO_equality_or_inequality_between_the_two_code_identities_is_enforced(self):
        for src in (genuine, same): o, rig, h = run(src); self.assertTrue(o.accepted_ok, (src, o.failures))        # same SHA and different SHAs are both accepted by the presence/echo check alone
    def test_missing_record_HELD_and_malformed_foreign_or_raising_evidence_refuse_before_acceptance_with_no_journal_effect(self):
        raising = lambda s: (_ for _ in ()).throw(RuntimeError())
        class D(dict): pass
        cases = [(lambda s: None, "RUN_PROVENANCE_HELD:NO_RECORD"), (raising, "RUN_PROVENANCE_SOURCE_RAISED"), (lambda s: D(genuine(s)), "RUN_PROVENANCE_MALFORMED"), (lambda s: [1], "RUN_PROVENANCE_MALFORMED"),
                 (lambda s: {k: v for k, v in genuine(s).items() if k != "evaluator_environment"}, "RUN_PROVENANCE_HELD:MISSING:evaluator_environment"), (lambda s: dict(genuine(s), composer_code_sha=""), "RUN_PROVENANCE_HELD:MISSING:composer_code_sha"),
                 (lambda s: dict(genuine(s), evaluator_code_sha=123), "RUN_PROVENANCE_MALFORMED")]
        for k in RP.SUBJECT_KEYS: cases.append((lambda s, k=k: dict(genuine(s), **{k: "x" * 8}), "RUN_PROVENANCE_FOREIGN_TO_THIS_RUN:" + k))
        for src, code in cases:
            o, rig, h = run(src); self.assertFalse(o.accepted_ok, code); self.assertIn(("RUN_PROVENANCE", code), o.failures, (code, o.failures)); self.assertEqual(h, 0, code); self.assertEqual(list(rig.store.list_prefix("run-provenance/")), [], code)      # nothing accepted, nothing stored
        self.assertTrue(run(genuine)[0].accepted_ok)                                                                                                                                                                      # exact restoration
    def test_the_source_defined_independence_relation_via_a_supplied_readback_same_SHA_distinct_implementation_positive_and_shared_core_negative(self):
        o, rig, h = run(same, ind()); self.assertTrue(o.accepted_ok, o.failures)                                                          # SAME SHA, supplied relation says independent evaluator path + no Builder core reuse: accepted
        ev = RP.read_evidence(rig.store, rig.journals.journal("XAUUSD/H4/mom3").read_from(1)[0].body(), require_independence=True); self.assertEqual(ev["independence"], {"evaluator_implementation_independent": True, "builder_core_routines_reused": False})
        shared = lambda a: dict(a, evaluator_implementation_independent=True, builder_core_routines_reused=True); notind = lambda a: dict(a, evaluator_implementation_independent=False, builder_core_routines_reused=False)
        raising = lambda a: (_ for _ in ()).throw(RuntimeError())
        cases = [(shared, "RUN_INDEPENDENCE_RELATION_FALSE"), (notind, "RUN_INDEPENDENCE_RELATION_FALSE"), (lambda a: None, "RUN_INDEPENDENCE_HELD:NO_RECORD"), (raising, "RUN_INDEPENDENCE_SOURCE_RAISED"), (lambda a: dict(ind()(a), builder_core_routines_reused="no"), "RUN_INDEPENDENCE_MALFORMED"),
                 (lambda a: {k: v for k, v in ind()(a).items() if k != "builder_core_routines_reused"}, "RUN_INDEPENDENCE_MALFORMED"), (lambda a: dict(ind()(a), composer_code_sha="c" * 40), "RUN_INDEPENDENCE_FOREIGN_TO_THIS_RUN_OR_IMPLEMENTATIONS:composer_code_sha"),
                 (lambda a: dict(ind()(a), evaluator_code_sha="c" * 40), "RUN_INDEPENDENCE_FOREIGN_TO_THIS_RUN_OR_IMPLEMENTATIONS:evaluator_code_sha"), (lambda a: dict(ind()(a), verification_hash="x" * 8), "RUN_INDEPENDENCE_FOREIGN_TO_THIS_RUN_OR_IMPLEMENTATIONS:verification_hash")]
        for src, code in ((genuine, None), (same, None)):                                                                                   # DIFFERENT SHAs do not prove independence: the shared-core relation still refuses
            for fn, code in cases:
                o, rig, h = run(src, fn); self.assertFalse(o.accepted_ok, code); self.assertIn(("RUN_PROVENANCE", code), o.failures, (code, o.failures)); self.assertEqual(h, 0, code); self.assertEqual(list(rig.store.list_prefix("run-provenance/")), [], code)
            self.assertTrue(run(src, ind())[0].accepted_ok)                                                                                 # restoration
        self.assertTrue(run(genuine)[0].accepted_ok)                                                                                        # legacy/no independence source: the relation is simply NOT claimed
    def test_evidence_linkage_a_cold_readback_gates_publication_and_a_missing_foreign_corrupt_or_drifted_record_refuses_before_PUBLISHABLE(self):
        o, rig, h = run(same, ind()); self.assertTrue(o.accepted_ok); fk = o.admission.feature_key; key = RP.evidence_key(o.verification.result_hash); good = rig.store.get(key)[0]
        def attempt(store, **k):
            j = qualified_journal_from_simulated(rig); n = j.head().seq
            try: publication.publish(j, fk, o.verification, provenance_store=store, **k); return None, j.head().seq - n
            except Refusal as e: return e.code, j.head().seq - n
        self.assertEqual(attempt(rig.store, require_independence=True), (None, 1))                                                          # genuine: published
        from stage_a.storage.object_store import InMemoryObjectStore as M
        self.assertEqual(attempt(M()), ("RUN_PROVENANCE_EVIDENCE_HELD:NOT_STORED", 0))                                                      # missing evidence: HELD, nothing published
        d = json.loads(good); d["body"]["subject"]["attempt_id"] = "OTHER"; d["check"] = __import__("hashlib").sha256(json.dumps(d["body"], sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        f = M(); f.put_if_absent(key, json.dumps(d, sort_keys=True, separators=(",", ":")).encode()); self.assertEqual(attempt(f), ("RUN_PROVENANCE_EVIDENCE_NOT_THIS_ACCEPTED_RUN", 0))       # a record of ANOTHER run under this key
        dr = M(); dr.put_if_absent(key, good.replace(b"ENV-COMPOSER-OPAQUE", b"ENV-COMPOSER-DRIFTED")); self.assertEqual(attempt(dr), ("RUN_PROVENANCE_EVIDENCE_CORRUPT", 0))                   # drift: the content check fails
        g = M(); g.put_if_absent(key, b"{not json"); self.assertEqual(attempt(g), ("RUN_PROVENANCE_EVIDENCE_CORRUPT", 0))
        e, rig2, _ = run(genuine); self.assertEqual(RP.read_evidence(rig2.store, rig2.journals.journal("XAUUSD/H4/mom3").read_from(1)[0].body())["independence"], None)
        j2 = qualified_journal_from_simulated(rig2); n = j2.head().seq
        with self.assertRaises(Refusal) as x: publication.publish(j2, e.admission.feature_key, e.verification, provenance_store=rig2.store, require_independence=True)
        self.assertEqual((x.exception.code, j2.head().seq - n), ("RUN_INDEPENDENCE_EVIDENCE_HELD:NOT_STORED", 0))                          # independence demanded but never established: HELD
        publication.publish(j2, e.admission.feature_key, e.verification, provenance_store=rig2.store)                                        # not demanded: publishes (provenance only)
        self.assertEqual(attempt(rig.store), (None, 1))                                                                                     # exact restoration
        k = qualified_journal_from_simulated(rig); publication.publish(k, fk, o.verification); self.assertEqual(k.head().seq, 2)             # legacy publish (no provenance_store) unchanged
    def test_a_self_consistent_REPLACEMENT_of_the_stored_evidence_is_refused_against_the_anchored_original_digest(self):
        o, rig, h = run(same, ind()); self.assertTrue(o.accepted_ok); fk = o.admission.feature_key; key = RP.evidence_key(o.verification.result_hash); b0, etag = rig.store.get(key); anchor = lambda body: o.provenance_evidence_digest
        self.assertEqual(o.provenance_evidence_digest, RP.evidence_digest(json.loads(b0)["body"]))
        def attempt(**k):
            j = qualified_journal_from_simulated(rig); n = j.head().seq
            try: publication.publish(j, fk, o.verification, provenance_store=rig.store, **k); return None, j.head().seq - n
            except Refusal as e: return e.code, j.head().seq - n
        self.assertEqual(attempt(require_independence=True, provenance_anchor=anchor), (None, 1))                                   # genuine original + recovered anchor
        ev = json.loads(b0)["body"]; ev["provenance"] = dict(ev["provenance"], composer_code_sha="f" * 40, composer_environment="FOREIGN-ENV", evaluator_code_sha="e" * 40)
        self.assertTrue(rig.store.put_if_match(key, RP.evidence_bytes(ev), etag))                                                  # same subject, OWN valid content check recomputed through public surfaces
        self.assertEqual(RP.read_evidence(rig.store, {k: ev["subject"][k] for k in ("attempt_id", "manifest_hash", "verification_hash", "materialization_hash")}, require_independence=True)["provenance"]["composer_environment"], "FOREIGN-ENV")      # the self-check alone cannot see it (documented limitation)
        self.assertEqual(attempt(require_independence=True, provenance_anchor=anchor), ("RUN_PROVENANCE_EVIDENCE_DIFFERS_FROM_ANCHORED_ORIGINAL", 0))
        self.assertEqual(attempt(provenance_anchor=lambda body: RP.evidence_digest(ev)), (None, 1))                                  # a CALLER-chosen digest of the replacement is not authority only when the anchor is independent: shown here as the boundary, anchor must be held outside the store
        for bad, code in ((lambda body: None, "RUN_PROVENANCE_ANCHOR_HELD:NO_EXPECTED_DIGEST"), (lambda body: 7, "RUN_PROVENANCE_ANCHOR_HELD:NO_EXPECTED_DIGEST"), (lambda body: (_ for _ in ()).throw(RuntimeError()), "RUN_PROVENANCE_ANCHOR_HELD:SOURCE_RAISED"), (lambda body: "0" * 64, "RUN_PROVENANCE_EVIDENCE_DIFFERS_FROM_ANCHORED_ORIGINAL")):
            self.assertEqual(attempt(provenance_anchor=bad), (code, 0))
        self.assertEqual(attempt(provenance_anchor=3), ("RUN_PROVENANCE_ANCHOR_PORT_INVALID", 0))
        g, e2 = rig.store.get(key); self.assertTrue(rig.store.put_if_match(key, b0, e2)); self.assertEqual(rig.store.get(key)[0], b0)    # exact original restored through the public CAS
        self.assertEqual(attempt(require_independence=True, provenance_anchor=anchor), (None, 1))
        j = qualified_journal_from_simulated(rig)
        for k in ({"require_independence": True}, {"provenance_anchor": anchor}):                                                    # a required gate with no store is never silently skipped
            with self.assertRaises(Refusal) as x: publication.publish(j, fk, o.verification, **k)
            self.assertEqual((x.exception.code, j.head().seq), ("RUN_PROVENANCE_STORE_REQUIRED_HELD", 1))
        l, lrig, _ = run("LEGACY"); self.assertIsNone(l.provenance_evidence_digest); publication.publish(qualified_journal_from_simulated(lrig), l.admission.feature_key, l.verification)   # legacy/non-opted path unchanged
    def test_a_different_record_under_the_same_verification_is_refused_before_acceptance_and_ports_are_validated(self):
        o, rig, h = run(genuine); self.assertTrue(o.accepted_ok); rig.pipe._provenance_source = lambda s: dict(s, **dict(PROV, composer_environment="ENV-OTHER"))
        n = len(rig.journals.journal("XAUUSD/H4/mom3").read_from(1)); r = rig.pipe.run(package(momentum_manifest()))
        self.assertIn(("RUN_PROVENANCE", "RUN_PROVENANCE_RECORD_DIFFERS_FROM_STORED"), r.failures); self.assertEqual(len(rig.journals.journal("XAUUSD/H4/mom3").read_from(1)), n)
        P = Rig().pipe.__class__
        with self.assertRaises(Refusal) as e: P(store=None, claims=None, journals=None, clock=None, events=None, provenance_source=3)
        self.assertEqual(e.exception.code, "PIPELINE_PROVENANCE_PORT_INVALID")
        with self.assertRaises(Refusal) as e: P(store=None, claims=None, journals=None, clock=None, events=None, independence_source=lambda a: a)
        self.assertEqual(e.exception.code, "PIPELINE_INDEPENDENCE_PORT_INVALID")
    def test_a_package_that_names_no_build_cannot_state_the_relation_and_is_HELD_not_defaulted(self):
        self.assertEqual(RP.check_run_provenance({"attempt_id": "a", "build_id": None, "manifest_hash": "m", "verification_hash": "v", "materialization_hash": "x"}, genuine), (["RUN_PROVENANCE_SUBJECT_NOT_DERIVABLE_HELD"], None))
if __name__ == "__main__": unittest.main()
