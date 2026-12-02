"""R43: the ML consumer-side INTEGRATION over the SAME objects the Tracker path produced (Gateway outcome + its final-resolution store), not a pile of unit-tested helpers.
One call, `MLConsumerPath.consume`, drives in order, each step on the real public candidate objects and each refusing/holding rather than inferring:
  1. `DatasetAuthority.request_binding`: the dataset manifest is linked to the consumer binding ONLY for an ML outcome the SAME Gateway and the SAME final store issued (reverse H1 link; no forward CONSUMER_BINDING field, no CBID == manifest-binding forcing);
  2. `receiver.build_row`: the Gateway-issued outcome is re-verified by the consumer (exact owned entry, hash re-derived, vintage, issued-by-this-gateway); a required non-delivery EXCLUDES the row (no consumption follows);
  3. the revoked-ancestry gate over the DECLARED union must be CLEAR (unknown/revoked => BLOCKED);
  4. the writer/finalizer facade `correlate` must be VERIFIED_AGAINST_REGISTRY for the named generation manifest (recorded write + granted finalize);
  5. the request snapshot is ISSUED by the generation registry (refuses an ineligible/revoked generation);
  6. all six joins are checked against the REAL registries' indexes (binding->manifest reverse index, manifest hash index, the issued snapshot) with the caller's join record, plus cross-object coherence (J1 binding id == the issued identity's binding id; J4/J5/snapshot name one generation).
  7. Health (R49): a `health` supplier (health.impact_supplier) derives the carried-upstream impact for THIS consumer from the governed ConsumerManifest closure; requiredness comes from the entry, never from the caller; a required use with no supplier is BLOCKED; non-required unknown is only named.
The result is ALWAYS `qualified=False` and lists `held` inputs (principal grants, J2 catalog, J3 Health service, J6 exposure ledger instances, native ML forward fields): source-owned inputs stay exactly held. Grants here are whatever the caller's registries were built with (test labels in tests); nothing is appointed."""
from dataclasses import dataclass
from ..errors import Refusal
from . import receiver as MLR, six_joins as SJ
from ..gateway.contracts import REQUIRED
def _s(x): return type(x) is str and bool(x)
@dataclass(frozen=True)
class MLConsumption:
    row: object
    binding_health: object
    gate: object
    generation: object
    snapshot: object
    joins: object
    blockers: tuple
    held: tuple
    qualified: bool = False
    @property
    def usable_for_simulation(self): return not self.blockers
HELD = ("ML_PRINCIPAL_GRANTS_ARE_CALLER_SUPPLIED_NOT_APPOINTED", "J2_CATALOG_SNAPSHOT_INSTANCE_IF_NOT_SUPPLIED", "J3_BIND_TIME_HEALTH_SERVICE_INSTANCE", "J6_EXPOSURE_LEDGER_INSTANCE", "DATASET_TO_GENERATION_KEY_NOT_SOURCE_DEFINED", "NATIVE_ML_FORWARD_CONSUMER_BINDING_FIELD_NOT_YET_NATIVE")
_SC = (str, int, float, bool, type(None), bytes)
def _typed_same(x, y):
    """Exact TYPED equality of opaque values, field by field (dataclass fields included): the same type at every level, no bool/int/float conflation, no coercion. True/False, or None for a shape not supported (caller HELDs)."""
    import dataclasses as _dc
    if type(x) is not type(y): return False if all(_dc.is_dataclass(v) or type(v) in _SC + (tuple, list, dict) for v in (x, y)) else None
    if type(x) in _SC: return x == y
    if _dc.is_dataclass(x) and not isinstance(x, type): x, y = {f.name: getattr(x, f.name) for f in _dc.fields(x)}, {f.name: getattr(y, f.name) for f in _dc.fields(y)}
    if type(x) in (tuple, list):
        if len(x) != len(y): return False
        r = [_typed_same(i, j) for i, j in zip(x, y)]
    elif type(x) is dict:
        if set(x) != set(y) or any(type(k) is not str for k in x): return False
        r = [_typed_same(x[k], y[k]) for k in x]
    else: return None
    return None if None in r else all(r)
class MLConsumerPath:
    def __init__(self, *, gateway, final_store, authority, generations, writer, tables, currentness=None, issuer=None):
        if any(x is None for x in (gateway, final_store, authority, generations, writer, tables)): raise Refusal("ports", code="ML_CONSUMER_PATH_PORT_MISSING")
        self._g, self._f, self._a, self._gr, self._w, self._t = gateway, final_store, authority, generations, writer, tables; self._cur = currentness; self._iss = issuer
        if issuer is not None and not issuer.bound_to(gateway): raise Refusal("issuer", code="ML_ISSUER_NOT_BOUND_TO_THIS_ROUTES_GATEWAY")
        if currentness is not None and not currentness.bound_to(authority._d, generations): raise Refusal("currentness", code="REVOCATION_CURRENTNESS_GATE_NOT_BOUND_TO_THIS_ROUTES_LEDGERS")      # the gate must read THIS route's authority dataset registry and generation registry; a foreign gate cannot certify itself     # R56: optional SUPPLIED RevocationCurrentnessGate
    def consume(self, caller, dataset_manifest, entry, outcome, request_id, *, row_id, generation_ref, generation_manifest_id, event, request_start_ts, joins, fence, vintage_mode="ORIGINAL_AS_OBSERVED", eligibility_reason, exclusion_reason_for_missing, catalog_snapshot=None, family_map=None, hypothesis_family_id=None, health=None, currentness_observation=None, currentness_use=None, response_package=None, response_context=None, feature_view=None, snapshot=None, consumer_h1=None, context_h2=None, alias_of_request_id=None, carried_evidence_sink=None, upstream_forecast_relation=None):
        if carried_evidence_sink is not None and health is None: raise Refusal("no carried decision to record", code="CARRIED_EVIDENCE_REQUIRES_HEALTH_SUPPLIER_HELD")      # R56: opted-in recording needs the supplier (checked before any effect)
        if self._iss is not None: self._iss.readback(request_id, "ML", response_package, response_context, outcome)      # R56: issued-package readback BEFORE any effect
        if upstream_forecast_relation is not None:                                                            # R56 BATCH 43 (MLCore p997; Root195/205): OPTIONAL SUPPLIED causal relation of the CONSUMED feature's upstream generation to THIS evaluated forecast event, validated BEFORE the first effect (dataset register / reverse link / snapshot)
            bl = self._upstream_forecast_blockers(entry, event, upstream_forecast_relation)
            if bl: return MLConsumption(None, None, None, None, None, None, tuple(bl), HELD)
        self._a.check_binding_request(caller, outcome, gateway=self._g, final_store=self._f, request_id=request_id)      # R56 Root233/235: issuer/identity refusals first (no effect), then the intrinsic row/build validation, and only then the authority writes
        row = MLR.build_row(row_id, generation_ref, [entry], [outcome], self._g, vintage_mode, eligibility_reason, exclusion_reason_for_missing, tables=self._t, expected_request_ids={(entry.feature_id, entry.feature_version): getattr(outcome, "request_id", None)})
        bh = self._a.request_binding(caller, dataset_manifest, outcome, gateway=self._g, final_store=self._f, request_id=request_id)           # refuses foreign / forged / unissued / re-linked
        if not row.included: return MLConsumption(row, bh, None, None, None, None, ("ROW_EXCLUDED_REQUIRED_DEPENDENCY_NOT_DELIVERED",), HELD)
        if bh is None: return MLConsumption(row, None, None, None, None, None, ("NO_DATASET_BINDING_LINK",), HELD)
        decision = None
        if health is not None:                                                                                  # R56 (BuildPlan s14A): decide ONCE, after issuance/subject validation and BEFORE the snapshot/any later effect; the optional SUPPLIED sink gets the SAME decision as candidate carried evidence
            decision = health.decide(dataset_manifest.dataset_manifest_id, "ML", entry)         # CANDIDATE relation: the ML consumer manifest id is the consumed dataset manifest id (unbound otherwise)
            if carried_evidence_sink is not None:
                from ..health.carried_evidence import record_decision; record_decision(carried_evidence_sink, "ML", dataset_manifest.dataset_manifest_id, entry, decision[0], decision[1])
        blockers = []
        if self._a._d.is_revoked(dataset_manifest.dataset_manifest_id): blockers.append("DATASET_REVOKED")                    # the ancestry gate looks at ANCESTORS; the consumed dataset itself being revoked is checked here
        gate = self._a.gate(dataset_manifest.dataset_manifest_id)
        if gate["verdict"] != "CLEAR": blockers.append("DATASET_ANCESTRY_" + gate["verdict"])
        corr = self._w.correlate(generation_manifest_id)
        if corr["status"] != "VERIFIED_AGAINST_REGISTRY": blockers.append("GENERATION_" + corr["status"])
        snap = None
        try: snap = self._gr.snapshot(request_id, event, generation_manifest_id, request_start_ts)
        except Refusal as e: blockers.append("SNAPSHOT_" + e.code)
        jr = None
        if isinstance(joins, dict) and isinstance(joins.get("J1_DATASET_MANIFEST"), dict) and joins["J1_DATASET_MANIFEST"].get("binding_id") != bh["binding_id"]: blockers.append("J1_BINDING_ID_NOT_THE_ISSUED_IDENTITYS")
        else:
            consumed = {(b.entry.feature_id.hex(), b.entry.feature_version) for b in row.bindings} | {(a.feature_id.hex(), a.feature_version) for a in row.absence_applied}
            jr = SJ.check_six_joins(joins, self._gr, fence=fence, consumed_features=consumed, catalog_snapshot=catalog_snapshot, request_snapshot=snap, dataset_manifests=self._a._d.manifest_index(), binding_to_manifest=self._a._d.binding_index(), consumer_binding_id=bh["binding_id"], family_map=family_map, hypothesis_family_id=hypothesis_family_id)
            blockers += ["JOINS_" + c + "_" + s for c, s, _ in jr.correlation if s in (SJ.MISMATCH, SJ.MISSING)] + ["JOIN_" + j + "_" + s for j, s, _ in jr.statuses if s in (SJ.MISMATCH, SJ.MISSING)]
        held = HELD
        if self._cur is None: held = held + ("REVOCATION_CURRENTNESS_GATE_NOT_SUPPLIED_HELD",)
        else:
            cb, ch = self._cur.check(currentness_observation, caller, currentness_use, dataset_manifest.dataset_manifest_id, generation_manifest_id); blockers += list(cb); held = held + ch
        if snapshot is not None:                                                                          # R53: each consumed ROW against the Core's resolved composition and the bound TRACKER_SNAPSHOT_MANIFEST (row_snapshot)
            from ..tracker.row_snapshot import row_snapshot_blockers, row_snapshot_held
            for b in row.bindings: blockers += list(row_snapshot_blockers(snapshot, b.entry))
            held = held + tuple(x for x in row_snapshot_held(snapshot, None) if x not in held)
        if feature_view is not None:                                                                      # R53: the Tracker REGISTRY section 14 thirteen duties over the registered view that this consumption reads
            blockers += self._view_blockers(feature_view, entry, row)
            held = held + ("VIEW_SOURCE_DEPENDENCY_VINTAGE_READBACK_NOT_BOUND_HELD",)      # p339 source/dependency identities+vintage: no source in hand relates the view's (ref, hash) sources to the delivered entry's source_or_causal_policy_ref, so that readback is NAMED, never inferred or passed
            if "expected_replay_identity" not in feature_view: held = held + ("TRACKER_ML_VIEW_IDENTITY_NOT_PINNED_HELD",)      # legacy scope, disclosed: without a caller-pinned identity a re-registered CHANGED manifest under the same id is judged on its own duties
        else: held = held + ("TRACKER_ML_FEATURE_VIEW_NOT_SUPPLIED",)
        ident = self._f.identity_of("ML", request_id)                                                      # R55: ALWAYS read back the pin of the issued ML identity (context requirement derives from it, not from optional arguments)
        if ident is not None: blockers += list(self._g.context_readback(request_id, ident, consumer_h1, context_h2, alias_of_request_id))
        elif consumer_h1 is not None or context_h2 is not None: blockers.append("CONTEXT_IDENTITY_NOT_ISSUED")
        required = getattr(entry, "requirement_class", None) == REQUIRED
        if health is None:
            if required: blockers.append("HEALTH_IMPACT_NOT_EVALUATED_FOR_REQUIRED_USE")          # a required use is never allowed by omission (R49)
            else: held = held + ("HEALTH_CARRIED_UPSTREAM_IMPACT_NOT_EVALUATED",)
        else:
            use, _imp = decision
            if use == "BLOCK_PROVEN_DEPENDENCY": blockers.append("HEALTH_PROVEN_DEPENDENCY_ON_FAILED_SUBJECT")
            elif use == "REFUSE_UNPROVEN_INDEPENDENCE": blockers.append("HEALTH_REQUIRED_ANCESTRY_UNPROVEN:" + str(getattr(_imp, "reason", "")))
            elif use.startswith("REFUSE_"): blockers.append("HEALTH_" + use)
            elif use.startswith("NO_SOURCE_RULE"): held = held + ("HEALTH_NO_SOURCE_RULE_UNDETERMINED_NON_REQUIRED_USE",)       # named, not decided
        return MLConsumption(row, bh, gate, corr, snap, jr, tuple(blockers), held)

    @staticmethod
    def _upstream_forecast_blockers(entry, event, rel):
        """`rel` = {"readback": callable(feature_id_hex, feature_version, event) -> dict|None, "expected_upstream": (upstream_model_id, upstream_generation_id)} (both SUPPLIED; opaque values, no codec/time-unit/enum). The independently supplied record must echo THIS consumed feature (`FEATURE` = (feature_id.hex(), feature_version)) and THIS event (`EVENT`, exact type+equality; the port is handed a detached copy of the event), name the EXPECTED upstream model and generation (`UPSTREAM_MODEL_ID`, `UPSTREAM_GENERATION_ID`) and state `CAUSAL_FOR_EVALUATED_FORECAST` is exactly True. Missing basis is HELD, a foreign/changed/malformed/raising/false relation blocks. Metadata presence or an echo is not causality, and a True from the supplier is the supplier's statement: no timestamp inequality or default is computed here, and the real relation instance stays HELD."""
        import copy
        if not (isinstance(rel, dict) and callable(rel.get("readback"))): return ["UPSTREAM_FORECAST_RELATION_INPUT_INVALID"]
        exp = rel0 = rel.get("expected_upstream")
        if callable(exp):                                                                                  # R56 BATCH 45: the expected basis may be a SUPPLIED readback of the stored ORIGINAL checked construction basis; read ONCE before the record callback
            try: exp = exp()
            except Exception: return ["UPSTREAM_FORECAST_RELATION_HELD:EXPECTED_BASIS_UNAVAILABLE"]
        if not (isinstance(exp, tuple) and len(exp) == 2 and all(_s(x) for x in exp)): return ["UPSTREAM_FORECAST_RELATION_INPUT_INVALID"]
        readback = rel["readback"]                                                                          # required basis PINNED before the external callback; every comparison below uses the pin
        try: fid, ver, ev0 = entry.feature_id.hex(), entry.feature_version, copy.deepcopy(event)
        except Exception: return ["UPSTREAM_FORECAST_RELATION_INPUT_INVALID"]
        try: rec = readback(fid, ver, copy.deepcopy(ev0))
        except Exception: return ["UPSTREAM_FORECAST_RELATION_READBACK_RAISED"]
        if rel.get("readback") is not readback or rel.get("expected_upstream") is not rel0: return ["UPSTREAM_FORECAST_RELATION_BASIS_CHANGED_BY_READBACK"]      # a callback-driven change of the supplied basis refuses, never compared to the rewritten expectation
        if rec is None: return ["UPSTREAM_FORECAST_RELATION_HELD:NO_RECORD"]
        if type(rec) is not dict: return ["UPSTREAM_FORECAST_RELATION_MALFORMED"]
        try: rec = copy.deepcopy(rec)
        except Exception: return ["UPSTREAM_FORECAST_RELATION_MALFORMED"]
        if rec.get("FEATURE") != (fid, ver): return ["UPSTREAM_FORECAST_RELATION_FOREIGN_FEATURE"]
        ev_same = _typed_same(rec.get("EVENT"), ev0)
        if ev_same is None: return ["UPSTREAM_FORECAST_RELATION_HELD:UNSUPPORTED_EVENT_SHAPE"]
        if not ev_same: return ["UPSTREAM_FORECAST_RELATION_FOREIGN_EVENT"]
        if (rec.get("UPSTREAM_MODEL_ID"), rec.get("UPSTREAM_GENERATION_ID")) != exp: return ["UPSTREAM_FORECAST_RELATION_UPSTREAM_DIFFERS_FROM_EXPECTED"]
        c = rec.get("CAUSAL_FOR_EVALUATED_FORECAST")
        if type(c) is not bool: return ["UPSTREAM_FORECAST_RELATION_HELD:CAUSAL_STATEMENT_MISSING_OR_NOT_BOOL"]
        if c is not True: return ["UPSTREAM_FORECAST_RELATION_CAUSAL_NOT_ESTABLISHED"]
        return []

    def _view_blockers(self, fv, entry, row):
        """`fv` = {"store": FeatureViewStore, "manifest_id": str, "resolvers": {evaluate keyword resolvers}, "symbol_of": callable(feature_id bytes) -> declared symbol | None}. Every non-PASS duty blocks (FAIL and HELD alike: an unbound duty is never a pass); a consumed feature
        must be one the registered view declares (exact symbol + version through the SUPPLIED subject-bound `symbol_of`; unmapped => blocked, never guessed), and the actual consumed ROW (via the supplied `row_of_transition` bridge from the delivered entry's canonical transition ref) must be one of the view's declared rows; without the bridge the row relation is HELD. Satisfying the duties authorizes nothing (p351)."""
        from . import tracker_ml_contract as TM
        if not isinstance(fv, dict) or any(k not in fv for k in ("store", "manifest_id", "resolvers", "symbol_of")): return ["TRACKER_ML_VIEW_INPUT_INVALID"]
        m = fv["store"].get(fv["manifest_id"])
        if m is None: return ["TRACKER_ML_VIEW_NOT_REGISTERED"]
        out = []
        if "expected_replay_identity" in fv:                                                              # R55 (reviewer item 6): the identity of the view the caller ORIGINALLY requested. Caller-supplied value (no hash rule/layout chosen here); the registered manifest must carry exactly it, and p349 below must recompute it from the body, so changed same-id content cannot pass an old pin
            pin = fv["expected_replay_identity"]
            if not (isinstance(pin, str) and pin.strip()): out.append("TRACKER_ML_VIEW_PIN_INVALID")
            elif m.replay_identity != pin: out.append("TRACKER_ML_VIEW_IDENTITY_PIN_MISMATCH")
        out += ["TRACKER_ML_DUTY_%s_%s" % (p, st) for p, (_n, st, _d) in TM.evaluate(m, store=fv["store"], **fv["resolvers"])["duties"].items() if st != TM.PASS]
        declared = {(f[0], f[1]) for f in m.features}; view_rows = set(m.rows); bridge = fv.get("row_of_transition")
        for b in row.bindings:
            sym = fv["symbol_of"](b.entry.feature_id) if callable(fv["symbol_of"]) else None
            if sym is None: out.append("CONSUMED_FEATURE_SYMBOL_UNMAPPED_HELD"); continue
            if (sym, b.entry.feature_version) not in declared: out.append("CONSUMED_FEATURE_NOT_DECLARED_IN_VIEW"); continue
            if b.entry.data_vintage_mode != m.data_vintage_mode: out.append("CONSUMED_VINTAGE_DIFFERS_FROM_VIEW"); continue         # R55 (reviewer, Registry p339 data vintage): the vintage actually DELIVERED must be the vintage the view declares; a RESTATED view with a valid new pin does not bless an ORIGINAL_AS_OBSERVED delivery. Exact string equality only: no vocabulary or mapping chosen
            # exact consumed ROW: the delivered entry carries the canonical transition ref of the row the Gateway served (RowPublication's committed origin). The SUPPLIED subject-bound `row_of_transition(ref)` must read that record back and
            # return (row_content_hash, materialization_version, step_index); the row-content hash is NOT compared with the delivered-feature hash (different domains). No bridge / unresolved (e.g. a legacy feature-version row) => explicit HELD, never a pass.
            try: got = None if bridge is None else bridge(b.entry.canonical_transition_ref)
            except Exception: got = None
            if not (isinstance(got, tuple) and len(got) == 3): out.append("CONSUMED_ROW_NOT_BOUND_TO_VIEW_HELD"); continue
            h, mv, step = got
            if mv != b.entry.materialization_version or step != b.entry.step_index: out.append("CONSUMED_ROW_DIFFERS_FROM_DELIVERED_ENTRY")
            elif (sym, h) not in view_rows: out.append("CONSUMED_ROW_NOT_IN_VIEW")
        return out
