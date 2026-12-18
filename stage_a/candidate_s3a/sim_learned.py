"""R91 OPT-IN SIM learned-feature option (isolated candidate package; imports NO test; no default module imports it; NOT authority; NOT a readiness claim; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; every value is SYNTHETIC).
The Feed delivers ONE feature. By default it is the neutral `base7` (NO learned lineage, ever). When the Feed config names `learned=[model, generation]` the feature the Feed delivers is instead a LEARNED-derived construction with its OWN symbol and wire feature id: it is built (fit refs, admitted fit generation, genuine ancestry closure, construction-bound upstream metadata) and ACCEPTED by the actual Tracker pipeline, and the SIM reads the expected upstream from the STORED original checked basis of THAT accepted run (`upstream_basis.expected_upstream_from_retained`) on its own rows store and feature journal, anchored to the pipeline outcome digest retained INDEPENDENTLY at acceptance (the `AnchorLedger`, held OUTSIDE every Feed role and carried separately across a restart).
Two DIFFERENT relationships are kept as separate records and never conflated: (1) the CONSTRUCTION dependency - the learned model/generation used to build the feature, with its training window and prediction time; (2) the FW RESULT produced LATER for the evaluated forecast. Equal opaque (model, generation) pairs are NOT evidence of either; the relationship is checked by identity AND by time order (`causality_problems`)."""
import dataclasses, json
from ..errors import Refusal
from ..identifiers import Scope, FeatureKey
from ..ml import closure as CL
from ..tracker.quant_intake_adapter import AncestryBinding, AncestryQueryReceipt, query_receipt_for
from ..tracker import upstream_basis as UB
from ..coordination.object_store_journal import ObjectStoreJournal
from ..storage.authority_class import SimulationStore

SYMBOL = "learned_r91"                  # the learned feature's own symbol (NEVER base7)
WIRE = bytes(range(96, 112))            # its own 16-byte wire feature id
FITS = {1: "a" * 64, 2: "b" * 64}       # SYNTHETIC admitted fit generations
FR = [{"generation": 2, "ref_hash": "b" * 64}]

def _node(i): return CL.ClosureNode(i, "NODE", "v1", "src:" + i)
def _edge(p, c, cls): return CL.ClosureEdge(p, c, cls, "ev:" + p + c, True)
def genuine_resolver(fk, mid, gid, fit_refs):
    """a SYNTHETIC honest resolver: it builds the closure for the query it was handed and echoes THAT query in its receipt"""
    rec = CL.ClosureRecord(closure_id="C1", subject_id="FEAT", subject_type="FEATURE", subject_version_or_hash="h", policy_id="P", policy_version="1", policy_hash="ph", nodes=tuple(_node(n) for n in ("FEAT", "MODEL", "GEN", "FIT2")),
                           edges=(_edge("MODEL", "FEAT", "LEARNED_DERIVED_MODEL_EDGE"), _edge("GEN", "MODEL", "MODEL_GENERATION_INPUT_EDGE"), _edge("FIT2", "GEN", "FITTED_TRANSFORM_EDGE")), unresolved_edges=(), unknown_edge_types=(), missing_required_edges=(), closure_complete=True, fw_taint_present=False,
                           fw_taint_source_ids=(), ml_fw_augmented_ancestry_present=False, admission_input_verdict="PASS", research_exposure_flags=(), computed_ts=5, resolver_id="R", resolver_version="1", resolver_hash="rh", final_closure_hash="fh")
    return AncestryBinding(record=rec, subject_node="FEAT", upstream_model_node="MODEL", upstream_generation_node="GEN", fit_ref_nodes={2: "FIT2"}, query_receipt=query_receipt_for(fk, mid, gid, fit_refs, "C1"))

@dataclasses.dataclass(frozen=True)
class LearnedSpec:
    model: str
    generation: str
    version: str = "mv"
    train_window: tuple = (0, 7)
    prediction_ts: int = 8
    def __post_init__(self):
        ok = (type(self.model) is str and self.model and type(self.generation) is str and self.generation and type(self.version) is str and self.version and type(self.train_window) is tuple and len(self.train_window) == 2 and all(type(x) is int and x >= 0 for x in self.train_window)
              and self.train_window[0] <= self.train_window[1] and type(self.prediction_ts) is int and self.prediction_ts >= 0)
        if not ok: raise Refusal("learned", code="SIM_LEARNED_SPEC_MALFORMED_HELD")
    @classmethod
    def from_cfg(cls, v):
        if v is None: return None
        if not (type(v) in (list, tuple) and len(v) == 2 and all(type(x) is str and x for x in v)): raise Refusal("learned", code="SIM_FEED_CONFIG_MALFORMED_HELD")
        return cls(v[0], v[1])
    def meta(self): return dict(UPSTREAM_MODEL_ID=self.model, UPSTREAM_MODEL_VERSION=self.version, UPSTREAM_TRAIN_WINDOW=self.train_window, UPSTREAM_PREDICTION_TS=self.prediction_ts, UPSTREAM_EVIDENCE_CLASS="ec", CAUSAL_GENERATION_METHOD="cgm", UPSTREAM_GENERATION_ID=self.generation)
    def metadata_source(self, fk, mid, gid):
        """the construction-bound upstream metadata RETAINED at construction (for the learned symbol only)"""
        if fk.feature_id != SYMBOL: return None
        return dict(self.meta(), SUBJECT=(fk.scope.instrument, fk.scope.timeframe, fk.feature_id, fk.feature_version, mid, gid))
    def apply(self, pkg):
        """the learned package: the SAME package with the construction-bound upstream values in its build output (never applied to base7)"""
        return dataclasses.replace(pkg, build_output=dict(pkg.build_output, **self.meta()), identity_fields=dict(pkg.identity_fields, parameters={"lookback_bars": 5}))

class AnchorLedger:
    """the ORIGINAL pipeline outcome digest of each accepted learned feature, retained INDEPENDENTLY at acceptance. It is NOT a Feed role and no image carries it: a restart must be GIVEN it (a JSON file/argument), so a store can never certify itself"""
    def __init__(self, d=None): self._d = dict(d or {})
    def capture(self, pipe):
        old = pipe.run
        def run(pkg):
            o = old(pkg); dg = getattr(o, "upstream_basis_digest", None)
            if dg and getattr(o, "admission", None) is not None and o.admission.feature_key is not None: self._d.setdefault(o.admission.feature_key.key(), dg)
            return o
        pipe.run = run
    def anchor(self, fk, body): return self._d.get(fk.key())
    def to_json(self): return json.dumps(self._d, sort_keys=True)
    @classmethod
    def from_json(cls, s):
        d = json.loads(s)
        if type(d) is not dict or not all(type(k) is str and type(v) is str for k, v in d.items()): raise Refusal("anchors", code="SIM_LEARNED_ANCHORS_MALFORMED_HELD")
        return cls(d)
    def __len__(self): return len(self._d)

class Construction:
    """the accepted construction as BOUND records (immutable): every field is read from the STORED accepted run of the feature the Feed delivers"""
    FIELDS = ("symbol", "wire_feature_id", "instrument", "timeframe", "version", "verification_hash", "attempt_id", "manifest_hash", "upstream", "train_window", "prediction_ts", "basis_digest")
    def __init__(self, **kw):
        if set(kw) != set(self.FIELDS): raise Refusal("construction", code="SIM_LEARNED_CONSTRUCTION_FIELDS_HELD")
        self.__dict__.update(kw)
    def as_dict(self): return {k: (list(v) if isinstance(v, tuple) else v) for k, v in ((k, getattr(self, k)) for k in self.FIELDS)}

def read_construction(rows_store, fk, anchors):
    """the expected upstream + the bound accepted-run identity, through FRESH handles over the Feed's own rows store and feature journal; anchored to the INDEPENDENT ledger. Any miss is a typed hold (never a guess)"""
    from ..replay import replay
    st = SimulationStore(rows_store); j = ObjectStoreJournal(st, fk.namespace(), "read-only-probe")      # a DIRECT handle that never calls acquire_epoch: a proof READ changes no byte (a FeatureJournalSet handle acquires an epoch and writes SIMULATION/head/*)
    pair = UB.expected_upstream_from_retained(st, j, fk, anchor=anchors.anchor)
    recs = list(j.read_from(1)) if j.head().seq else []; sv = replay(fk.namespace(), recs).get(fk.feature_version); body = sv.accepted_body
    basis, dg = UB.read_basis(st, body, with_digest=True)
    tw = basis.get("UPSTREAM_TRAIN_WINDOW"); pts = basis.get("UPSTREAM_PREDICTION_TS")
    if not (type(pts) is int and type(tw) in (list, tuple) and len(tw) == 2 and all(type(x) is int for x in tw)): raise Refusal(fk.key(), code="SIM_LEARNED_CONSTRUCTION_TIMES_MISSING_HELD")
    return Construction(symbol=fk.feature_id, wire_feature_id=WIRE.hex(), instrument=fk.scope.instrument, timeframe=fk.scope.timeframe, version=fk.feature_version, verification_hash=body["verification_hash"], attempt_id=body["attempt_id"], manifest_hash=body["manifest_hash"],
                        upstream=tuple(pair), train_window=tuple(tw), prediction_ts=pts, basis_digest=dg)

def causality_problems(c, *, feature_event_time, forecast_time, result_eligible_from):
    """explicit time-order + cycle checks between the CONSTRUCTION dependency and the later FW RESULT (the two are distinct relationships; coincident opaque pairs prove nothing either way). All strict: nothing is backdated"""
    out = []
    if not c.train_window[0] <= c.train_window[1] < c.prediction_ts: out.append("CONSTRUCTION_TRAINING_NOT_BEFORE_ITS_PREDICTION")
    if not c.prediction_ts < feature_event_time: out.append("CONSTRUCTION_PREDICTION_NOT_BEFORE_THE_FEATURE_EVENT")
    if not feature_event_time < forecast_time: out.append("FEATURE_EVENT_NOT_BEFORE_THE_EVALUATED_FORECAST")
    if not c.prediction_ts < result_eligible_from: out.append("CONSTRUCTION_PREDICTION_NOT_BEFORE_THE_FW_RESULT_IS_ELIGIBLE")      # cycle guard: the FW result can never be an input of a construction that finished earlier
    return out
