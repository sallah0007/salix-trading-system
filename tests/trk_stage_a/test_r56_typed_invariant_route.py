"""R56 (Root finding on #244/#246): DEDICATED negative bodies for the typed manifest's declared invariant through the ACTUAL typed route: (a) RowAcceptor refusal + typed RowPublication after restoration, (b) row maintenance + BOTH actual consumers (FW deliver / ML deliver_ml),
with ref-echo, false-rule, held-resolver, resolver-raise and malformed-identity modes, genuine restoration, and the unrelated healthy BASE feature (B, own declared ancestry) still delivering while the affected feature A is denied. Resolvers/rule bodies are TEST stand-ins
(no grammar/opcode invented); the typed tables are PROVISIONAL; single-process SIM stores; the A ancestry declaration is a supplied test action. Clears no gate."""
import dataclasses as dc
from stage_a.errors import Refusal
from stage_a.schema.encoding import Ref
from stage_a.tracker import row_maintenance as RM, row_publication as RP
from stage_a.tracker.verification import row_step_verifier as VR
from stage_a.tracker.materialization import row_store as RS
from stage_a.schema import independent as X
from . import test_r55_typed_maintenance_positive as TP, row_profile_typed as RPT
from .test_r53_row_acceptance import T, SCHEMA, H as RH, _ref_step, _i_enc, _i_dec
from .test_r53_row_route_delivery import R
from . import test_schema_annex as SA
H32 = b"\x11" * 32
def resolver(mode):
    if mode == "true": return lambda ref: (H32, (lambda st, p, i: True), ref)
    if mode == "held": return None
    if mode == "false": return lambda ref: (H32, (lambda st, p, i: False), ref)
    if mode == "echo": return lambda ref: (H32, (lambda st, p, i: True), dc.replace(ref, target_id=b"another"))
    if mode == "short": return lambda ref: (b"\x11" * 31, (lambda st, p, i: True), ref)
    if mode == "raise": return lambda ref: (_ for _ in ()).throw(RuntimeError("resolver down"))
    raise AssertionError(mode)
BAD = ("held", "false", "echo", "short", "raise")
class TypedInvariantRoute(TP.Typed):
    def setUp(self):
        super().setUp(); self.c.declare_ancestry_complete("UP", "src-up"); self.c.declare_ancestry_complete(self.o["A"][0].key(), "src-a")                          # A becomes eligible: a later denial is NOT the ancestry hold; B is the independent BASE
    def regm(self, tag, mode):
        p = self.prof(self.src, typed_manifest_check=self.port()); p["invariant_resolver"] = resolver(mode); return self.reg(p, tag)
    def verify(self, tag, i, mode):
        h = self.chain[tag][i][1].row_hash; row = self.rows.load(h); pred = None if row.predecessor_row_hash is None else self.rows.load(row.predecessor_row_hash.hex()); xs = {"in0": 1.0, "in1": 2.0, "in2": 4.0}
        return h, VR.verify_row_step(row=row, predecessor=pred, schema=SCHEMA, reference_step=_ref_step, decode=_i_dec, encode=_i_enc, resolve_inputs=lambda d: {"declared": [(r, hh, xs[r.target_id.decode()]) for r, hh in d]}, input_symbols={"x": 0},
            recompute_row_hash=lambda r: X.row_hash(__import__("stage_a.tracker.materialization.row_store", fromlist=["x"]).independent_dict(T, r), T.enums).hex(), expect_row_hash=h, schema_registry=lambda v: __import__("copy").deepcopy(SCHEMA),
            typed_manifest_check=self.port(), invariant_resolver=resolver(mode))
    def test_acceptor_refuses_every_non_true_declared_invariant_then_typed_publication_succeeds_after_restoration(self):
        for mode in BAD:
            h, res = self.verify("A", 2, mode); self.assertNotEqual(res.status, "PASS", mode)
            with self.assertRaises(Refusal) as e: self.acc.accept(h, verification_result=res, verification_evidence_ref=Ref("VERIFICATION_EVIDENCE_REF", b"row-step", b"v1", bytes.fromhex(res.result_hash)), currentness_state="CURRENT", status_event="PUBLISHABLE")
            self.assertEqual(e.exception.code, "VERIFICATION_NOT_PASS", mode)
        h, res = self.verify("A", 2, "true"); self.assertEqual(res.status, "PASS", res)
        self.acc.accept(h, verification_result=res, verification_evidence_ref=Ref("VERIFICATION_EVIDENCE_REF", b"row-step", b"v1", bytes.fromhex(res.result_hash)), currentness_state="CURRENT", status_event="PUBLISHABLE")        # restoration: the same row is accepted
        fk, co = self.o["A"][0], self.o["A"][1]
        out = RP.RowPublication(co._path, self.a.rig.journals, self.rows, T, self.a.rig.store, typed_binding=TP.TM.TypedManifestBinding(self.ts, self.mapping)).publish(fk, h, "SIM_CUR", sequence=3, visible_at=50, published_projection_hash=RH, data_vintage_mode="ORIGINAL_AS_OBSERVED", source_or_causal_policy_ref=R("pol"))
        self.assertIsNotNone(out)
    def test_maintenance_and_both_consumers_deny_the_affected_feature_for_every_bad_mode_while_the_unrelated_BASE_delivers_and_true_restores(self):
        self.regm("A", "true"); self.regm("B", "true"); self.assertEqual([x[2] for x in self.maint(13, "A")], ["VERIFIED"]); self.assertEqual([x[2] for x in self.maint(13, "B")], ["VERIFIED"])
        self.delivered("A", "a-base", 0, 14); self.delivered("B", "b-base", 0, 14); n = 15                                                                                      # both healthy first: the denials below are NOT a vacuous ancestry hold
        for mode in BAD:
            self.regm("A", mode); r = RM.verify_stored_rows(self.regm("A", mode)); self.assertNotEqual(r["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED", (mode, r))
            self.assertEqual([x[2] for x in self.maint(n, "A")], ["RECORDED_NOT_PASS"], mode); self.denied("A", "a-%s" % mode, 0, n + 1)                                         # affected A: FW refuses and ML excludes
            self.regm("B", "true"); self.assertEqual([x[2] for x in self.maint(n + 1, "B")], ["VERIFIED"], mode); self.delivered("B", "b-%s" % mode, 0, n + 2); n += 4                       # unrelated healthy BASE B still delivers to both
        self.regm("A", "true"); self.assertEqual([x[2] for x in self.maint(n, "A")], ["VERIFIED"]); self.delivered("A", "a-back", 0, n + 1)                                         # genuine restoration of the SAME rows

for _n in [n for n in dir(TP.Typed) if n.startswith("test_") and n not in ("test_acceptor_refuses_every_non_true_declared_invariant_then_typed_publication_succeeds_after_restoration", "test_maintenance_and_both_consumers_deny_the_affected_feature_for_every_bad_mode_while_the_unrelated_BASE_delivers_and_true_restores")]: setattr(TypedInvariantRoute, _n, None)
