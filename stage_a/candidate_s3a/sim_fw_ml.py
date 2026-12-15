"""R84/R85 candidate SIM FW -> ML augmented-lineage adapter (isolated, NON-AUTHORITATIVE; CAND_/SIM_ codes only; no production activation).

Manager R84 finding: the existing `AugmentedDesk` associates an ML rebind (`association = BOUND`) with ADMINISTRATIVE evidence only: the FW outcome return may be WITHHELD, UNDETERMINED_HELD or STRUCTURAL_PASS_CANDIDATE (all `delivered=False`), no predictive owner is consulted, and `MLConsumerPath._upstream_forecast_blockers` compares two OPAQUE strings (the supplied record and the supplied expected pair) without resolving either against any FW result.

DISTINCT OBJECTS (never conflated here): (1) the H3 structural outcome (`OutcomeReturn.decision`, `delivered` always False), (2) the Tracker delivery (the Gateway-issued FW `Binding`), (3) the FW request/return record (`FWReturnRecord`), (4) the predictive result (model, generation, output, lineage, uncertainty/support/OOD/dependency interval/research exposure), (5) the ML rebind and its H1 association. `SimAugmentedAdapter.resolve` returns usable SIM evidence only when ALL of: the rebind is verified AND BOUND (administrative, necessary, NEVER sufficient); the FW outcome is STRUCTURAL_PASS_CANDIDATE; the Gateway issued the FW Binding; a named SUPPLIED synthetic predictive-result port returns an exact `PredictiveResult` whose request/return/lineage/manifest equal the desk's own records and whose seven reference carriers equal the ML `AugmentedInput`'s; the result is immutable per return id. `upstream_relation` then derives the EXPECTED (model, generation) from that resolved result: a made-up pair supplied on both sides of the older relation can no longer pass because the expected side is not caller-supplied.
LIMITS (stated): no predictive owner exists in the repository (no module relates an FW outcome to an UPSTREAM_MODEL_ID/GENERATION_ID): the port is a SUPPLIED SYNTHETIC stand-in named `predictive_port`, its absence is HELD, and the real interface is MISSING. Evidence is never `qualified`: ML_STANDALONE qualification and forecast qualification stay held (`require_standalone_qualified` still refuses). Research exposure is carried as an opaque ref, not interpreted."""
import dataclasses, hashlib, json
from ..errors import Refusal
from ..gateway.contracts import Binding
from ..gateway import outcome_series as H
from ..gateway import durable_final_store as DF
from ..schema.encoding import Ref
from ..ml.augmented_desk import AugmentedBinding

REFS = ("uncertainty_ref", "ood_ref", "dependency_interval_ref", "generation_identity_ref", "research_exposure_ref", "support_ref")
_STRS = ("fw_request_id", "return_id", "ml_manifest_id", "model_id", "generation_id", "output_hash")
_ALLREFS = ("lineage_ref", "upstream_feature_ref", "window_ref") + REFS

def _s(x): return type(x) is str and bool(x)
def _refj(r): return [r.ref_type, bytes(r.target_id).hex(), bytes(r.target_version).hex(), None if r.target_hash is None else bytes(r.target_hash).hex()]
def _refr(j): return Ref(j[0], bytes.fromhex(j[1]), bytes.fromhex(j[2]), None if j[3] is None else bytes.fromhex(j[3]))
def _dump(o): return json.dumps(o, sort_keys=True, separators=(",", ":")).encode()
def binding_digest(b):
    """exact content digest of a Gateway-issued Binding (type-preserving canonical encoding; an in-place edit of the issued object changes it)"""
    return hashlib.sha256(_dump(DF.encode(b))).hexdigest()

def derive_feature_ref(fw_binding):
    """R86 SYNTHETIC reference carrier (none exists in the repository): the upstream FEATURE reference DERIVED from the ACTUAL Gateway-issued FW Binding (feature id, feature version, quant manifest hash); never taken from a result"""
    e = fw_binding.entry
    return Ref("SIM_FEATURE", bytes(e.feature_id), str(e.feature_version).encode("utf-8"), hashlib.sha256(_dump(["F", bytes(e.feature_id).hex(), str(e.feature_version), bytes(e.quant_manifest_hash).hex()])).digest())
def derive_window_ref(fw_identity, fw_binding):
    """R86 SYNTHETIC reference carrier: the upstream WINDOW reference DERIVED from the FW final identity (scope, window fence) and the issued entry (instrument, timeframe, step, event time)"""
    e = fw_binding.entry
    return Ref("SIM_WINDOW", str(fw_identity.window_fence_id).encode("utf-8"), str(e.step_index).encode("ascii"), hashlib.sha256(_dump(["W", fw_identity.consumer_id, fw_identity.manifest_or_dataset_binding_id, fw_identity.scope, fw_identity.window_fence_id, bytes(e.instrument_id).hex(), bytes(e.timeframe_id).hex(), e.step_index, e.event_time])).digest())

@dataclasses.dataclass(frozen=True)
class PredictiveResult:
    """the SYNTHETIC predictive result of ONE FW return (the named stand-in for the missing predictive owner; it carries NO authority until a `SimPredictiveIssuer` has PERSISTED it)"""
    fw_request_id: str; return_id: str; ml_manifest_id: str; model_id: str; generation_id: str; output_hash: str
    lineage_ref: Ref; uncertainty_ref: Ref; ood_ref: Ref; dependency_interval_ref: Ref; generation_identity_ref: Ref; research_exposure_ref: Ref; support_ref: Ref
    output_bytes: bytes = b""; upstream_feature_ref: object = None; window_ref: object = None; eligible_from: object = None
    forecast_time: object = None      # R89: the forecast time BOUND AT ISSUANCE (an independent decision record, distinct from the source availability fence); optional so earlier Feed issuance bytes are unchanged, REQUIRED by the adapter
    def __post_init__(self):
        if not all(_s(getattr(self, n)) for n in _STRS) or not all(isinstance(getattr(self, n), Ref) for n in _ALLREFS) \
                or type(self.output_bytes) is not bytes or not self.output_bytes or type(self.eligible_from) is not int or self.eligible_from < 0:
            raise Refusal("predictive", code="SIM_AUG_PREDICTIVE_RESULT_MALFORMED_HELD")
        if self.forecast_time is not None and (type(self.forecast_time) is not int or self.forecast_time < 0): raise Refusal("predictive", code="SIM_AUG_PREDICTIVE_RESULT_MALFORMED_HELD")
        if self.output_hash != hashlib.sha256(self.output_bytes).hexdigest(): raise Refusal("predictive", code="SIM_AUG_PREDICTIVE_OUTPUT_HASH_DIFFERS_HELD")
    def to_json(self):
        d = {n: getattr(self, n) for n in _STRS}; d.update({n: _refj(getattr(self, n)) for n in _ALLREFS}); d["output_bytes"] = self.output_bytes.hex(); d["eligible_from"] = self.eligible_from
        if self.forecast_time is not None: d["forecast_time"] = self.forecast_time
        return d
    @staticmethod
    def from_json(d):
        try: return PredictiveResult(**{n: d[n] for n in _STRS}, **{n: _refr(d[n]) for n in _ALLREFS}, output_bytes=bytes.fromhex(d["output_bytes"]), eligible_from=d["eligible_from"], forecast_time=d.get("forecast_time"))
        except Refusal: raise
        except Exception as e: raise Refusal("predictive", code="SIM_AUG_PREDICTIVE_RESULT_MALFORMED_HELD") from e

@dataclasses.dataclass(frozen=True)
class IssuedPredictive:
    result: PredictiveResult; issuance_id: str; rebind_digest: str; fw_digest: str = ""

class SimPredictiveIssuer:
    """SIM stand-in for the (absent) predictive owner: ISSUES one immutable predictive result per FW return and PERSISTS it in the supplied durable object store (put-if-absent), so a fresh adapter or a restart sees the SAME first issuance and a second different issuance refuses. It also records the digest of the Gateway-issued ML rebind it was issued against."""
    def __init__(self, store):
        if store is None or not callable(getattr(store, "get", None)) or not callable(getattr(store, "put_if_absent", None)): raise Refusal("issuer", code="SIM_AUG_ISSUER_STORE_MISSING_HELD")
        self._st = store
    @staticmethod
    def _key(return_id): return "SIMULATION/predictive/" + hashlib.sha256(return_id.encode()).hexdigest()
    def issue(self, result, *, rebind, fw_binding):
        if not isinstance(result, PredictiveResult) or not isinstance(rebind, Binding) or not isinstance(fw_binding, Binding): raise Refusal("issue", code="SIM_AUG_PREDICTIVE_RESULT_MALFORMED_HELD")
        body = _dump({"result": result.to_json(), "rebind_digest": binding_digest(rebind), "fw_digest": binding_digest(fw_binding)})
        try:
            self._st.put_if_absent(self._key(result.return_id), body)      # first writer wins; the winner is read back below
            got = self._st.get(self._key(result.return_id))
        except Exception as e: raise Refusal(result.return_id, code="SIM_AUG_ISSUER_STORE_FAILED_HELD") from e
        if got is None: raise Refusal(result.return_id, code="SIM_AUG_ISSUER_STORE_FAILED_HELD")
        if got[0] != body: raise Refusal(result.return_id, code="SIM_AUG_PREDICTIVE_RESULT_IMMUTABLE_HELD")
        return self.lookup(result.fw_request_id, result.return_id)
    def lookup(self, fw_request_id, return_id):
        try: got = self._st.get(self._key(return_id))
        except Exception as e: raise Refusal(return_id, code="SIM_AUG_ISSUER_STORE_FAILED_HELD") from e
        if got is None: return None
        try: j = json.loads(got[0])
        except Exception as e: raise Refusal(return_id, code="SIM_AUG_PREDICTIVE_RESULT_MALFORMED_HELD") from e
        r = PredictiveResult.from_json(j["result"])
        if r.fw_request_id != fw_request_id or r.return_id != return_id: raise Refusal(return_id, code="SIM_AUG_PREDICTIVE_RESULT_FOR_ANOTHER_RETURN_HELD")
        return IssuedPredictive(r, hashlib.sha256(got[0]).hexdigest(), j["rebind_digest"], j.get("fw_digest", ""))
    def is_persisted(self, issued):
        if not isinstance(issued, IssuedPredictive): return False
        try: got = self._st.get(self._key(issued.result.return_id))
        except Exception as e: raise Refusal(issued.result.return_id, code="SIM_AUG_ISSUER_STORE_FAILED_HELD") from e
        return got is not None and hashlib.sha256(got[0]).hexdigest() == issued.issuance_id and json.loads(got[0])["result"] == issued.result.to_json()      # read from the STORE itself, never through an overridable lookup

@dataclasses.dataclass(frozen=True)
class AugmentedEvidence:
    ml_manifest_id: str; return_id: str; fw_request_id: str; model_id: str; generation_id: str; output_hash: str; lane: str
    issuance_id: str = ""; usable_for_simulation: bool = True
    qualified: bool = False          # NEVER set here: forecast / ML_STANDALONE qualification stay held

class SimForecastDecisions:
    """R90 SYNTHETIC independent forecast-time decision records (their OWN durable role, put-if-absent, one per ML request). A forecast time that differs from the Gateway-issued binding fence is legitimate ONLY with such a record bound to the exact request, the exact issued binding content, the fence and the time; the record is written BEFORE strict use and carries no authority beyond that binding. Never inferred from a caller echo; unknown holds"""
    def __init__(self, store):
        if store is None or not callable(getattr(store, "get", None)) or not callable(getattr(store, "put_if_absent", None)): raise Refusal("decisions", code="SIM_AUG_FORECAST_DECISION_STORE_MISSING_HELD")
        self._st = store
    @staticmethod
    def _key(request_id): return "SIMULATION/forecast-decision/" + hashlib.sha256(str(request_id).encode()).hexdigest()
    def record(self, request_id, ml_binding, forecast_time):
        if not (_s(request_id) and isinstance(ml_binding, Binding) and type(forecast_time) is int and not isinstance(forecast_time, bool) and forecast_time >= 0): raise Refusal("decision", code="SIM_AUG_FORECAST_DECISION_MALFORMED_HELD")
        body = _dump({"request_id": request_id, "binding_digest": binding_digest(ml_binding), "fence": ml_binding.fence, "forecast_time": forecast_time, "labels": ["SIM_ONLY", "NO_AUTHORITY"]})
        self._st.put_if_absent(self._key(request_id), body); got = self._st.get(self._key(request_id))
        if got is None or (got[0] if isinstance(got, tuple) else got) != body: raise Refusal(request_id, code="SIM_AUG_FORECAST_DECISION_ALREADY_RECORDED_DIFFERENTLY_HELD")      # first writer wins; a different later record is refused
        return json.loads(body)
    def lookup(self, request_id):
        got = self._st.get(self._key(request_id))
        if got is None: return None
        try: d = json.loads(got[0] if isinstance(got, tuple) else got)
        except ValueError as e: raise Refusal(request_id, code="SIM_AUG_FORECAST_DECISION_MALFORMED_HELD") from e
        return d

class SimAugmentedAdapter:
    def __init__(self, desk, outcome_desk, gateway, issuer, forecast_decisions=None):
        if desk is None or outcome_desk is None or gateway is None or not isinstance(issuer, SimPredictiveIssuer): raise Refusal("adapter", code="SIM_AUG_ADAPTER_PART_MISSING_HELD")
        if forecast_decisions is not None and not isinstance(forecast_decisions, SimForecastDecisions): raise Refusal("adapter", code="SIM_AUG_ADAPTER_PART_MISSING_HELD")
        self._d, self._od, self._g, self._iss, self._fd = desk, outcome_desk, gateway, issuer, forecast_decisions
    def _issued_h1(self, cur):
        fs = getattr(self._g, "final_store", None)
        if fs is None or not hasattr(fs, "identity_of") or not hasattr(fs, "pin_of"): raise Refusal(cur.rebind_request_id, code="SIM_AUG_ISSUED_H1_NOT_AVAILABLE_HELD")
        ident = fs.identity_of("ML", cur.rebind_request_id); pin = fs.pin_of(ident) if ident is not None else None
        ctx = pin[-1] if isinstance(pin, (list, tuple)) and pin else None
        h1 = ctx.get("H1") if isinstance(ctx, dict) else None
        if not isinstance(h1, dict): raise Refusal(cur.rebind_request_id, code="SIM_AUG_ISSUED_H1_NOT_AVAILABLE_HELD")          # no owning H1 evidence: the class is never assumed
        return ident, h1
    def resolve(self, manifest_id, aug, *, as_of=None):
        cur = self._d.result_for(manifest_id)
        if not isinstance(cur, AugmentedBinding) or cur.verified is not True: raise Refusal(str(manifest_id), code="SIM_AUG_REBIND_NOT_VERIFIED_HELD")
        if cur.association != "BOUND": raise Refusal(manifest_id, code="SIM_AUG_ASSOCIATION_NOT_BOUND_HELD")         # necessary, administrative, never sufficient
        look = getattr(self._d, "return_record", None)
        if not callable(look): raise Refusal(cur.return_id, code="SIM_AUG_OWNING_RETURN_LOOKUP_MISSING_HELD")          # the owning desk's PUBLIC read-only lookup; never its private store
        ret = look(cur.return_id)
        if ret is None: raise Refusal(cur.return_id, code="SIM_AUG_RETURN_UNKNOWN_HELD")
        ident, h1 = self._issued_h1(cur)                                                                                 # the ACTUALLY ISSUED H1 (the Gateway's pin), not a supplied one
        if h1.get("GENERATION_AUTHORITY_CLASS") != "ML_FW_AUGMENTED": raise Refusal(str(h1.get("GENERATION_AUTHORITY_CLASS")), code="SIM_AUG_GENERATION_CLASS_NOT_AUGMENTED_HELD")
        if (h1.get("CONSUMER_BINDING_ID"), getattr(ident, "manifest_or_dataset_binding_id", None)) != (cur.consumer_binding_id, cur.manifest_or_dataset_binding_id): raise Refusal(manifest_id, code="SIM_AUG_BINDING_IDS_DIFFER_FROM_ISSUED_H1_HELD")
        out = self._od.return_for(ret.fw_request_id)
        from ..fw.outcome_desk import OutcomeReturn      # R95: FW-only class, imported only where an FW return is checked
        if not isinstance(out, OutcomeReturn): raise Refusal(ret.fw_request_id, code="SIM_AUG_FW_RETURN_NOT_ISSUED_HELD")
        if out.decision.status != H.PASS_STRUCTURAL: raise Refusal(out.decision.status, code="SIM_AUG_FW_STRUCTURAL_OUTCOME_NOT_PASS_HELD")      # WITHHELD / UNDETERMINED_HELD never feed ML
        if not isinstance(self._g.outcome(ret.fw_request_id, "FW"), Binding): raise Refusal(ret.fw_request_id, code="SIM_AUG_FW_TRACKER_DELIVERY_NOT_ISSUED_HELD")   # H3 structure is not Tracker delivery
        if not isinstance(aug, __import__("stage_a.ml.receiver", fromlist=["AugmentedInput"]).AugmentedInput): raise Refusal("aug", code="SIM_AUG_INPUT_MALFORMED_HELD")
        issued_b = self._g.outcome(cur.rebind_request_id, "ML")
        if not isinstance(issued_b, Binding) or aug.gateway_rebind is not issued_b: raise Refusal(manifest_id, code="SIM_AUG_REBIND_NOT_THE_GATEWAY_ISSUED_ONE_HELD")
        if aug.gateway_rebind.request_id != cur.rebind_request_id: raise Refusal(manifest_id, code="SIM_AUG_REBIND_REQUEST_DIFFERS_HELD")
        if type(as_of) is not int: raise Refusal(manifest_id, code="SIM_AUG_CAUSAL_AS_OF_NOT_SUPPLIED_HELD")
        try: got = self._iss.lookup(ret.fw_request_id, ret.return_id)
        except Refusal: raise
        except Exception as e: raise Refusal(ret.return_id, code="SIM_AUG_PREDICTIVE_PORT_RAISED_HELD") from e
        if got is None: raise Refusal(ret.return_id, code="SIM_AUG_PREDICTIVE_RESULT_MISSING_HELD")                  # no persisted issuance: the FW signal is never read directly, and unissued strings are nothing
        if not self._iss.is_persisted(got): raise Refusal(ret.return_id, code="SIM_AUG_PREDICTIVE_RESULT_NOT_PERSISTED_HELD")
        r = got.result
        if (r.fw_request_id, r.return_id, r.ml_manifest_id) != (ret.fw_request_id, ret.return_id, manifest_id): raise Refusal(ret.return_id, code="SIM_AUG_PREDICTIVE_RESULT_FOR_ANOTHER_RETURN_HELD")
        if binding_digest(issued_b) != got.rebind_digest: raise Refusal(manifest_id, code="SIM_AUG_REBIND_CONTENT_DIFFERS_FROM_ISSUANCE_HELD")        # an in-place edit (step / row / payload) of the issued Binding is caught
        fw_b = self._g.outcome(ret.fw_request_id, "FW"); fs = getattr(self._g, "final_store", None); fw_id = fs.identity_of("FW", ret.fw_request_id) if fs is not None and hasattr(fs, "identity_of") else None
        if fw_id is None: raise Refusal(ret.fw_request_id, code="SIM_AUG_FW_IDENTITY_UNAVAILABLE_HELD")                  # unsourced: held, never assumed
        if binding_digest(fw_b) != got.fw_digest: raise Refusal(ret.fw_request_id, code="SIM_AUG_FW_BINDING_CONTENT_DIFFERS_FROM_ISSUANCE_HELD")
        if r.upstream_feature_ref != derive_feature_ref(fw_b): raise Refusal(ret.return_id, code="SIM_AUG_FEATURE_REF_NOT_DERIVED_FROM_THE_FW_BINDING_HELD")
        if r.window_ref != derive_window_ref(fw_id, fw_b): raise Refusal(ret.return_id, code="SIM_AUG_WINDOW_REF_NOT_DERIVED_FROM_THE_FW_BINDING_HELD")
        if r.lineage_ref != ret.lineage_ref or r.lineage_ref != aug.fw_lineage_ref: raise Refusal(ret.return_id, code="SIM_AUG_PREDICTIVE_LINEAGE_DIFFERS_HELD")
        for n in REFS:
            if getattr(r, n) != getattr(aug, "fw_generation_identity_ref" if n == "generation_identity_ref" else n): raise Refusal(n, code="SIM_AUG_PREDICTIVE_REF_DIFFERS_FROM_AUGMENTED_INPUT_HELD")
        if r.eligible_from < fw_b.entry.event_time: raise Refusal(ret.return_id, code="SIM_AUG_PREDICTIVE_ELIGIBLE_BEFORE_THE_FW_EVENT_HELD")      # a prediction cannot be eligible before the FW event it is derived from
        if r.eligible_from > as_of: raise Refusal(ret.return_id, code="SIM_AUG_PREDICTIVE_NOT_CAUSALLY_ELIGIBLE_HELD")
        ft = h1.get("ELIGIBILITY_AS_OF_T")                                                                               # R88: the ACTUAL evaluated forecast time of the ML window is the issued H1's as-of; FW evidence, its availability and the predictive eligibility must all be knowable AT it (an `as_of` argument never moves it)
        if type(ft) is not int or type(ft) is bool: raise Refusal(manifest_id, code="SIM_AUG_ML_FORECAST_TIME_NOT_TYPED_HELD")
        if type(r.forecast_time) is not int: raise Refusal(ret.return_id, code="SIM_AUG_PREDICTIVE_FORECAST_TIME_NOT_BOUND_HELD")      # R89: the forecast time must be bound by the ISSUED decision itself
        fw_pin = fs.pin_of(fw_id); fw_h1 = fw_pin[-1].get("H1") if isinstance(fw_pin, (list, tuple)) and fw_pin and isinstance(fw_pin[-1], dict) else None
        fw_ft = fw_h1.get("ELIGIBILITY_AS_OF_T") if isinstance(fw_h1, dict) else None
        if type(fw_ft) is not int or type(fw_ft) is bool: raise Refusal(ret.fw_request_id, code="SIM_AUG_FW_WINDOW_TIME_NOT_AVAILABLE_HELD")
        if not (ft == r.forecast_time == fw_ft): raise Refusal("ml %s / issued %s / fw window %s" % (ft, r.forecast_time, fw_ft), code="SIM_AUG_FORECAST_TIME_CONFLICT_HELD")      # three independent records of ONE window: the ML pin, the issued decision and the FW pin must agree; a supplied time never decides
        if not isinstance(ml_b := self._g.outcome(cur.rebind_request_id, "ML"), Binding) or type(ml_b.fence) is not int: raise Refusal(manifest_id, code="SIM_AUG_SOURCE_FENCE_NOT_AVAILABLE_HELD")      # the Gateway-ISSUED binding's fence: the independent source-knowledge fence
        if ft < ml_b.fence: raise Refusal("forecast %s before the source fence %s" % (ft, ml_b.fence), code="SIM_AUG_FORECAST_BEFORE_THE_SOURCE_FENCE_HELD")      # a forecast cannot precede the knowledge it consumes, whatever any record says
        if ft != ml_b.fence:      # a DIFFERENT forecast time needs an independently pinned decision record (three agreeing caller echoes are not authority)
            rec = self._fd.lookup(cur.rebind_request_id) if self._fd is not None else None
            want = {"request_id": cur.rebind_request_id, "binding_digest": binding_digest(ml_b), "fence": ml_b.fence, "forecast_time": ft}
            if rec is None or any(rec.get(k) != v for k, v in want.items()): raise Refusal("forecast %s fence %s" % (ft, ml_b.fence), code="SIM_AUG_FORECAST_TIME_NOT_INDEPENDENTLY_PINNED_HELD")
        if fw_b.entry.event_time > ft: raise Refusal(ret.fw_request_id, code="SIM_AUG_FW_EVENT_AFTER_THE_ML_FORECAST_TIME_HELD")
        if fw_b.entry.available_asof > ft: raise Refusal(ret.fw_request_id, code="SIM_AUG_FW_NOT_AVAILABLE_AT_THE_ML_FORECAST_TIME_HELD")
        if r.eligible_from > ft: raise Refusal(ret.return_id, code="SIM_AUG_PREDICTIVE_AFTER_THE_ML_FORECAST_TIME_HELD")
        return AugmentedEvidence(manifest_id, ret.return_id, ret.fw_request_id, r.model_id, r.generation_id, r.output_hash, cur.lane, got.issuance_id)
    def upstream_relation(self, manifest_id, aug, readback, *, as_of=None, accepted_upstream=None):
        """the `upstream_forecast_relation` for `MLConsumerPath.consume`: the supplied RECORD readback stays the caller's, the EXPECTED pair is the PERSISTED issuance's (never supplied).
        R90: with `accepted_upstream` (a zero-argument callable that reads the STORED accepted construction basis, e.g. `upstream_basis.expected_upstream_from_retained`) the expected value is an effect-time callback: it re-resolves the persisted issuance, reads the accepted basis, and REFUSES (the consumer reports `EXPECTED_BASIS_UNAVAILABLE`, zero effects) unless the accepted basis equals the issued exact pair. The accepted basis is never copied from the answer under test; a loss, substitution or mutation between construction and the callback is re-read. Without it the legacy relation is returned and is LABELLED `accepted_basis_bound=False` (default behaviour preserved; never strict evidence)"""
        ev = self.resolve(manifest_id, aug, as_of=as_of)
        if not callable(readback): raise Refusal("readback", code="SIM_AUG_RELATION_READBACK_MISSING_HELD")
        if accepted_upstream is None: return dict(readback=readback, expected_upstream=(ev.model_id, ev.generation_id), accepted_basis_bound=False)
        if not callable(accepted_upstream): raise Refusal("accepted_upstream", code="SIM_AUG_ACCEPTED_BASIS_PORT_MALFORMED_HELD")
        def expected():
            now = self.resolve(manifest_id, aug, as_of=as_of); issued = (now.model_id, now.generation_id)      # re-resolved at the effect instant: a changed or withdrawn issuance refuses here
            if issued != (ev.model_id, ev.generation_id) or now.issuance_id != ev.issuance_id: raise Refusal(manifest_id, code="SIM_AUG_ISSUANCE_CHANGED_SINCE_RELATION_HELD")
            acc = accepted_upstream()
            if not (isinstance(acc, tuple) and len(acc) == 2 and all(type(x) is str and x for x in acc)): raise Refusal(manifest_id, code="SIM_AUG_ACCEPTED_BASIS_UNKNOWN_HELD")
            if acc != issued: raise Refusal(manifest_id, code="SIM_AUG_ACCEPTED_BASIS_DIFFERS_FROM_ISSUED_HELD")
            return issued
        return dict(readback=readback, expected_upstream=expected, accepted_basis_bound=True)


def h1_carrier(kind, request_id, identity, entry, fence, *, authority_class=None, resolved_at=0):
    """R87 SYNTHETIC H1 carrier built from the ACTUAL request: its request id, the exact identity (consumer, manifest/dataset binding id, scope, window), the entry's feature id/version, the eligibility fence and the pinned health resolution time - NOT placeholder strings. Every digest field is a SHA-256 over those actual values (a SIM derivation, not an adopted governed hash). `authority_class` is the ML generation authority class ('ML_FW_AUGMENTED' | 'ML_STANDALONE'); FW carries none. Returns a plain dict for `consumer_h1=`."""
    import hashlib as _h
    if kind not in ("FW", "ML") or (kind == "FW") != (authority_class is None) or authority_class not in (None, "ML_FW_AUGMENTED", "ML_STANDALONE"): raise Refusal(kind, code="SIM_H1_CARRIER_ARGUMENTS_HELD")
    d8 = lambda *p: _h.sha256("|".join(map(str, p)).encode("utf-8")).hexdigest()
    base = (identity.consumer_id, identity.manifest_or_dataset_binding_id, identity.scope, identity.window_fence_id, request_id, entry.feature_id, entry.feature_version, fence)
    h = {"CONSUMER_BINDING_ID": "CB-" + d8(*base)[:16], "CONSUMER_ID": kind, "TARGET_CONSUMER": kind, "REQUEST_ID": request_id, "BOUND_PAYLOAD_OR_PACKAGE_ID": "PKG-" + d8("pkg", *base)[:16], "PACKAGE_HASH": d8("package", *base), "PACKAGE_CLASS": kind + "_PACKAGE",
         "PURPOSE": "SIM_" + kind, "TEMPORAL_CONTRACT_ID": "TC-" + d8("tc", fence)[:12], "SOURCE_VINTAGE_CAUSAL_POLICY_ID": "SVC-" + d8("svc", fence)[:12], "RESOLVER_POLICY_ID": "RP-" + d8("rp", kind)[:12], "FINAL_PACKAGE_HASH": d8("final", *base), "BOUND_HEALTH_RESOLUTION_REF": "HR-" + d8("hr", *base)[:12],
         "BOUND_FEATURE_IDS_AND_VERSIONS": [[_txt(entry.feature_id), _txt(entry.feature_version)]], "ELIGIBILITY_AS_OF_T": fence, "OMISSIONS_EXCLUSIONS_REASON_CODES": [], "CREATED_TS": resolved_at, "ISSUER": "TRACKER_CONSUMER_GATEWAY", "BOUND_HEALTH_RESOLVED_AT": resolved_at, "RESOLUTION_VISIBILITY_WATERMARK": resolved_at,
         "MANIFEST_OR_DATASET_BINDING_ID": identity.manifest_or_dataset_binding_id}
    if kind == "ML": h.update(ML_MANIFEST_CLASS="OFFICIAL_ML_TRAINING_MANIFEST", GENERATION_AUTHORITY_CLASS=authority_class)
    return h
def _txt(x): return x.decode("latin-1") if isinstance(x, (bytes, bytearray)) else str(x)
