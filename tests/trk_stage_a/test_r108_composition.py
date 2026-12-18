"""R108 item 9 / 02a (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the MANDATORY strict caller through the ACTUAL `Composition.accept_and_publish -> pipeline.run` (not a helper-only call).
Manager repro on R107 (bare strict-pin pipe): a duty-hook callback sets `q.request_record['PURPOSE_STATEMENT'] = 'different purpose'`; the pipe consumed the claim with the changed purpose and zero associations, and the next admission was refused. `StrictReturn` protected the original, but the strict path was not wired through Composition. Now `StrictComposition` (same module) accepts only a `StrictReturn` and refuses a supplied outcome. NOT claimed: atomicity inside `pipeline.py` (pinned blob untouched; an isolated proposal is in the closeout); only the duty hook is guarded; legacy Composition and defaults unchanged."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.composer import order_authority as OA
from stage_a.composer.build_gate import accept_build_start as abs_
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.tracker import composition as CO, sim_publication_path as SP, quant_intake_adapter as QA
from stage_a.tracker.quant_intake_adapter import admit
from stage_a.tracker.strict_return import StrictReturn, StrictComposition
from .fixtures import Rig, package, SIM_CONF
from .test_r29_intake_order import issue, br, rec
from .test_r25_scheduler import core
from .test_r37_sim_publication_path import SPEC, supplied
from .test_r38_composition import RES, AP, _g
def code(fn, *a, **k):
    try: fn(*a, **k); return None
    except Refusal as e: return e.code
def build(strict, side="FORWARD_WALK"):
    rig = Rig(); r = rec(); oid = OA.order_id_for("cand-1"); pkg = package(order_id=oid, request_record=copy.deepcopy(r)); a = admit(pkg, accepted_fit_generations=rig.fits, conformance=SIM_CONF)
    issue(rig.claims, subject_key=a.subject_key); abs_(rig.claims, oid, br()); rig.pipe.use_order_pin_policy(QA.PIN_POLICY_STRICT_SIM); fk = a.feature_key
    sj = ObjectStoreJournal(rig.store, "SIMPUB-" + fk.scope.instrument, "w"); sj.acquire_epoch(); path = SP.SimulationPublicationPath(rig.store, rig.journals.journal(fk.namespace()), sj, SPEC); c = core()
    kw = dict(journals=rig.journals, store=rig.store, core=c, path=path, gateway_factory=lambda proj: _g(proj, c), l2_scope_resolver=RES)
    co = StrictComposition(pipeline=StrictReturn(rig.pipe, rig.claims), **kw) if strict else CO.Composition(pipeline=rig.pipe, **kw)
    return rig, pkg, co, oid
def tamper(rig):
    """the Manager's callback: change the REQUEST on the live package from the duty hook"""
    real = rig.pipe._duty_source
    def cb(q, adm):
        q.request_record["PURPOSE_STATEMENT"] = "different purpose"; return real(q, adm)
    rig.pipe._duty_source = cb; return real
class Strict(unittest.TestCase):
    def test_1_the_genuine_request_publishes_through_the_strict_composition_and_replays(self):
        rig, pkg, co, oid = build(True); r = co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP); self.assertNotIn("HELD", r.status); self.assertEqual(rig.claims.claim("CLAIM:REQ-1")["state"], "CONSUMED")
    def test_2_a_callback_changing_the_purpose_cannot_reach_the_live_package_through_the_strict_composition_and_the_bare_composition_still_shows_the_defect(self):
        rig, pkg, co, oid = build(True); orig = pkg.request_record["PURPOSE_STATEMENT"]; tamper(rig); c = code(co.accept_and_publish, pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP)
        self.assertIsNone(c); self.assertEqual(pkg.request_record["PURPOSE_STATEMENT"], orig, "the callback only ever saw a copy"); self.assertEqual(rig.claims.claim("CLAIM:REQ-1")["state"], "CONSUMED")
        rig2, pkg2, co2, _ = build(False); tamper(rig2); code(co2.accept_and_publish, pkg2, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP)
        self.assertEqual(pkg2.request_record["PURPOSE_STATEMENT"], "different purpose", "control: the bare Composition lets the hook change the live request (legacy default unchanged, defect shown)"); self.assertEqual(rig2.claims.claim("CLAIM:REQ-1")["state"], "CONSUMED")
    def test_3_only_a_strict_return_is_accepted_and_a_supplied_outcome_is_refused(self):
        rig = Rig(); kw = dict(journals=rig.journals, store=rig.store, core=core(), path=None, gateway_factory=lambda p: None)
        self.assertEqual(code(StrictComposition, pipeline=rig.pipe, **kw), "SIM_STRICT_COMPOSITION_NEEDS_A_STRICT_RETURN_HELD")
        rig, pkg, co, oid = build(True); r = co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, accept_fn=lambda p: None); self.assertEqual(r.status, "HELD_STRICT_COMPOSITION_SUPPLIED_OUTCOME_NOT_ALLOWED"); self.assertIsNone(rig.claims.claim("CLAIM:REQ-1"))
    def test_4_a_callback_touching_the_callers_original_by_closure_is_held_and_the_duty_hook_is_restored(self):
        rig, pkg, co, oid = build(True); real = rig.pipe._duty_source
        def cb(q, adm): pkg.request_record["PURPOSE_STATEMENT"] = "closure-touched"; return real(q, adm)      # reaches the CALLER's original through a closure, not the passed copy
        rig.pipe._duty_source = cb; c = code(co.accept_and_publish, pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP)
        self.assertIsNotNone(c, "held, not published"); self.assertNotEqual((rig.claims.claim("CLAIM:REQ-1") or {}).get("state"), "CONSUMED"); self.assertIs(rig.pipe._duty_source, cb, "the strict wrapper restored the callback it found (it never installs its own permanently)")
if __name__ == "__main__": unittest.main()
