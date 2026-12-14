"""R84 candidate SIM FW -> ML augmented-lineage adapter (isolated, NON-AUTHORITATIVE; CAND_/SIM_ codes only; no production activation).

Manager R84 finding: the existing `AugmentedDesk` associates an ML rebind (`association = BOUND`) with ADMINISTRATIVE evidence only: the FW outcome return may be WITHHELD, UNDETERMINED_HELD or STRUCTURAL_PASS_CANDIDATE (all `delivered=False`), no predictive owner is consulted, and `MLConsumerPath._upstream_forecast_blockers` compares two OPAQUE strings (the supplied record and the supplied expected pair) without resolving either against any FW result.

DISTINCT OBJECTS (never conflated here): (1) the H3 structural outcome (`OutcomeReturn.decision`, `delivered` always False), (2) the Tracker delivery (the Gateway-issued FW `Binding`), (3) the FW request/return record (`FWReturnRecord`), (4) the predictive result (model, generation, output, lineage, uncertainty/support/OOD/dependency interval/research exposure), (5) the ML rebind and its H1 association. `SimAugmentedAdapter.resolve` returns usable SIM evidence only when ALL of: the rebind is verified AND BOUND (administrative, necessary, NEVER sufficient); the FW outcome is STRUCTURAL_PASS_CANDIDATE; the Gateway issued the FW Binding; a named SUPPLIED synthetic predictive-result port returns an exact `PredictiveResult` whose request/return/lineage/manifest equal the desk's own records and whose seven reference carriers equal the ML `AugmentedInput`'s; the result is immutable per return id. `upstream_relation` then derives the EXPECTED (model, generation) from that resolved result: a made-up pair supplied on both sides of the older relation can no longer pass because the expected side is not caller-supplied.
LIMITS (stated): no predictive owner exists in the repository (no module relates an FW outcome to an UPSTREAM_MODEL_ID/GENERATION_ID): the port is a SUPPLIED SYNTHETIC stand-in named `predictive_port`, its absence is HELD, and the real interface is MISSING. Evidence is never `qualified`: ML_STANDALONE qualification and forecast qualification stay held (`require_standalone_qualified` still refuses). Research exposure is carried as an opaque ref, not interpreted."""
import dataclasses
from ..errors import Refusal
from ..gateway.contracts import Binding
from ..gateway import outcome_series as H
from ..schema.encoding import Ref
from ..ml.augmented_desk import AugmentedBinding
from ..fw.outcome_desk import OutcomeReturn

REFS = ("uncertainty_ref", "ood_ref", "dependency_interval_ref", "generation_identity_ref", "research_exposure_ref", "support_ref")

def _s(x): return type(x) is str and bool(x)

@dataclasses.dataclass(frozen=True)
class PredictiveResult:
    """the SUPPLIED synthetic predictive result of ONE FW return (the named stand-in for the missing predictive owner)"""
    fw_request_id: str; return_id: str; ml_manifest_id: str; model_id: str; generation_id: str; output_hash: str
    lineage_ref: Ref; uncertainty_ref: Ref; ood_ref: Ref; dependency_interval_ref: Ref; generation_identity_ref: Ref; research_exposure_ref: Ref; support_ref: Ref
    def __post_init__(self):
        if not all(_s(getattr(self, n)) for n in ("fw_request_id", "return_id", "ml_manifest_id", "model_id", "generation_id", "output_hash")) or not isinstance(self.lineage_ref, Ref) or not all(isinstance(getattr(self, n), Ref) for n in REFS):
            raise Refusal("predictive", code="SIM_AUG_PREDICTIVE_RESULT_MALFORMED_HELD")

@dataclasses.dataclass(frozen=True)
class AugmentedEvidence:
    ml_manifest_id: str; return_id: str; fw_request_id: str; model_id: str; generation_id: str; output_hash: str; lane: str
    usable_for_simulation: bool = True
    qualified: bool = False          # NEVER set here: forecast / ML_STANDALONE qualification stay held

class SimAugmentedAdapter:
    def __init__(self, desk, outcome_desk, gateway, predictive_port):
        if desk is None or outcome_desk is None or gateway is None or not callable(predictive_port): raise Refusal("adapter", code="SIM_AUG_ADAPTER_PART_MISSING_HELD")
        self._d, self._od, self._g, self._port = desk, outcome_desk, gateway, predictive_port; self._saved = {}
    def resolve(self, manifest_id, aug):
        cur = self._d.result_for(manifest_id)
        if not isinstance(cur, AugmentedBinding) or cur.verified is not True: raise Refusal(str(manifest_id), code="SIM_AUG_REBIND_NOT_VERIFIED_HELD")
        if cur.association != "BOUND": raise Refusal(manifest_id, code="SIM_AUG_ASSOCIATION_NOT_BOUND_HELD")         # necessary, administrative
        ret = self._d._ret.get(cur.return_id)                                                                         # the desk's own immutable return record (read-only use of the owning desk's store)
        if ret is None: raise Refusal(cur.return_id, code="SIM_AUG_RETURN_UNKNOWN_HELD")
        out = self._od.return_for(ret.fw_request_id)
        if not isinstance(out, OutcomeReturn): raise Refusal(ret.fw_request_id, code="SIM_AUG_FW_RETURN_NOT_ISSUED_HELD")
        if out.decision.status != H.PASS_STRUCTURAL: raise Refusal(out.decision.status, code="SIM_AUG_FW_STRUCTURAL_OUTCOME_NOT_PASS_HELD")      # WITHHELD / UNDETERMINED_HELD never feed ML
        if not isinstance(self._g.outcome(ret.fw_request_id, "FW"), Binding): raise Refusal(ret.fw_request_id, code="SIM_AUG_FW_TRACKER_DELIVERY_NOT_ISSUED_HELD")   # H3 structure is not Tracker delivery
        if not isinstance(aug, __import__("stage_a.ml.receiver", fromlist=["AugmentedInput"]).AugmentedInput): raise Refusal("aug", code="SIM_AUG_INPUT_MALFORMED_HELD")
        try: got = self._port(ret.fw_request_id, ret.return_id)
        except Refusal: raise
        except Exception as e: raise Refusal(ret.return_id, code="SIM_AUG_PREDICTIVE_PORT_RAISED_HELD") from e
        if got is None: raise Refusal(ret.return_id, code="SIM_AUG_PREDICTIVE_RESULT_MISSING_HELD")                  # no predictive owner: the FW signal is never read directly
        if not isinstance(got, PredictiveResult): raise Refusal(ret.return_id, code="SIM_AUG_PREDICTIVE_RESULT_MALFORMED_HELD")
        if (got.fw_request_id, got.return_id, got.ml_manifest_id) != (ret.fw_request_id, ret.return_id, manifest_id): raise Refusal(ret.return_id, code="SIM_AUG_PREDICTIVE_RESULT_FOR_ANOTHER_RETURN_HELD")
        if got.lineage_ref != ret.lineage_ref or got.lineage_ref != aug.fw_lineage_ref: raise Refusal(ret.return_id, code="SIM_AUG_PREDICTIVE_LINEAGE_DIFFERS_HELD")
        for n in REFS:
            if getattr(got, n) != getattr(aug, "fw_generation_identity_ref" if n == "generation_identity_ref" else n): raise Refusal(n, code="SIM_AUG_PREDICTIVE_REF_DIFFERS_FROM_AUGMENTED_INPUT_HELD")
        if aug.gateway_rebind.request_id != cur.rebind_request_id: raise Refusal(manifest_id, code="SIM_AUG_REBIND_REQUEST_DIFFERS_HELD")
        old = self._saved.get(ret.return_id)
        if old is not None and old != got: raise Refusal(ret.return_id, code="SIM_AUG_PREDICTIVE_RESULT_IMMUTABLE_HELD")      # a re-supplied different result never replaces the first
        self._saved[ret.return_id] = got
        return AugmentedEvidence(manifest_id, ret.return_id, ret.fw_request_id, got.model_id, got.generation_id, got.output_hash, cur.lane)
    def upstream_relation(self, manifest_id, aug, readback):
        """the `upstream_forecast_relation` for `MLConsumerPath.consume`: the supplied RECORD readback stays the caller's, the EXPECTED pair is the RESOLVED predictive result's (never supplied)"""
        ev = self.resolve(manifest_id, aug)
        if not callable(readback): raise Refusal("readback", code="SIM_AUG_RELATION_READBACK_MISSING_HELD")
        return dict(readback=readback, expected_upstream=(ev.model_id, ev.generation_id))
