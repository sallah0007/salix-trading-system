"""R38: the ACTUAL COMPOSITION CALLER around `pipeline.run` (closeout 16.6). One bounded sequence over the REAL parts, each step through the owning module's public path, stopping at the first refusal (fail closed; the step log says how far it got):
  1 `pipeline.run(pkg)`                       -> accepted receipt (SIMULATION class here; qualified acceptance stays held on the duty evidence)
  2 Core `declare_dependency` per supplied upstream (EXACT dependency scope: the feature's own key -> its supplied upstream keys; nothing inferred)
  3 `reverification.reverify_accepted`         -> Core Recording Health evidence (COMPOSED_RECOMPUTATION, simulation-labelled)
  4 `stored_values.persist/record_stored_value_maintenance` (optional, when stored-value inputs are supplied)  -> L2 outcome in the SAME Core, same-class preflight
  5 `SimulationPublicationPath.commit` + `status_projection` + `feed(gateway)`  -> owning-HEAD-bound committed status/rows, Gateway publishes decoded rows
  6 `deliver(...)`: Core `gateway_health(... require_ancestry=True)` -> Gateway `resolve_window` (durable store) -> `fw.receiver.receive_verified`.
Health scope: `gateway_health` is asked for exactly (subject key, feature_version) with an explicit HealthBinding; an UNKNOWN required ancestry stays NOT acceptable (NonDelivery HEALTH_UNACCEPTABLE) until `declare_ancestry_complete` was called with a SUPPLIED source ref; this caller never declares ancestry on its own.
Nothing here mints a gate, a status mapping (the caller's `status_token` goes through the caller's `status_map`), a principal or a provider claim. Same ClaimService/Core/Gateway objects as the rest of the Tracker, no parallel copies."""
import copy, dataclasses, json, types
from .accepted_binding import bind_accepted
from dataclasses import dataclass, field
from typing import Optional
from ..errors import Refusal
from ..gateway import contracts as G
from ..ml import receiver as MLR
from . import reverification as RV
from . import stored_values as SV
from . import l2_scope as L2S
from .accepted_manifest import read_accepted_manifest
from ..storage.byte_primitives import canonical_bytes, domain_hash
@dataclass(frozen=True)
class L2Applicability:
    """R39: an EXPLICIT, caller-supplied governed applicability/verification-contract scope for the stored-value (L2) comparison of this feature (Registry 206/208-212). This module defines no scope, contract or vocabulary and guesses no NOT_APPLICABLE: no scope => HELD (L2 UNAVAILABLE in the Core); `required=True` with no stored inputs => UNAVAILABLE; `required=False` only records the supplied scope refs on the result (the Core then keeps its own calculation from the evidence it holds)."""
    scope_ref: str; contract_ref: str; required: bool
    def __post_init__(self):
        if not (isinstance(self.scope_ref, str) and self.scope_ref and isinstance(self.contract_ref, str) and self.contract_ref and type(self.required) is bool): raise Refusal("l2_applicability", code="COMPOSITION_L2_APPLICABILITY_INVALID")
@dataclass
class CompositionResult:
    status: str; steps: list = field(default_factory=list); outcome: object = None; untrusted_supplied: object = None; recovery_verification: object = None; recovery_health_reaffirmed: object = None; feature_key: object = None; reverification: object = None; stored_values: Optional[dict] = None; published_rows: int = 0; projection: object = None; l2_scope: Optional[dict] = None; status_event: Optional[dict] = None; audit: Optional[dict] = None
    def log(self, step, state, detail=""): self.steps.append((step, state, detail)); return self
import threading
_RECOVERY_LOCK = threading.Lock()
def _derived_stage(store, pkg, mh, adm=None, cert_hash=None, report_hash=None):
    """The trusted stage label is DERIVED from durable evidence, never read from (or compared with) the supplied outcome. CANONICAL_ACCEPTANCE when the separated flow left no staged acceptance input for THIS operation. SEPARATED_ACCEPTED only when that staged input is the separated flow's exact canonical shape AND is bound field by field to THIS package, admission, certification and rebuilt report (R57 amendment 7 item 5: merely seeding the key with `{}` or arbitrary bytes proves nothing); any other bytes under the key leave the neutral ACCEPTED_STAGE_PROVENANCE_UNPROVEN. The label is a provenance check, not authentication: it carries no authority."""
    from ..ops.separated_handlers import operation_id, ACCEPTIN_FIELDS
    from .reverification import strict_load
    opid = operation_id(pkg.request_id, pkg.attempt_id, mh); g = store.get("sep/acceptin/" + opid)
    if g is None: return "CANONICAL_ACCEPTANCE"
    ai = strict_load(g[0]); fk = getattr(adm, "feature_key", None)
    if (type(ai) is dict and set(ai) == ACCEPTIN_FIELDS and all(type(v) is str and v for v in ai.values()) and fk is not None
            and ai["operation"] == opid and (ai["request_id"], ai["attempt_id"], ai["manifest_hash"]) == (pkg.request_id, pkg.attempt_id, mh)
            and (ai["instrument"], ai["timeframe"], ai["feature_id"], ai["feature_version"]) == (fk.scope.instrument, fk.scope.timeframe, fk.feature_id, fk.feature_version)
            and cert_hash is not None and ai["cert_hash"] == cert_hash and report_hash is not None and ai["report_hash"] == report_hash): return "SEPARATED_ACCEPTED"
    return "ACCEPTED_STAGE_PROVENANCE_UNPROVEN"
class Composition:
    def __init__(self, *, pipeline, journals, store, core, path, gateway_factory, upstream=None, l2_scope_resolver=None):
        """path: SimulationPublicationPath over the SAME feature journal namespace; gateway_factory(projection) -> SimulatedGateway (the caller chooses watermark/final_store/health_source; this module does not)."""
        for n, o in (("pipeline", pipeline), ("journals", journals), ("store", store), ("core", core), ("path", path)):
            if o is None: raise Refusal(n, code="COMPOSITION_PART_MISSING")
        if not callable(gateway_factory): raise Refusal("gateway_factory", code="COMPOSITION_PART_MISSING")
        self._p, self._js, self._st, self._core, self._path, self._gf = pipeline, journals, store, core, path, gateway_factory; self._up = dict(upstream or {}); self.gateway = None; self._l2r = l2_scope_resolver; self._sv = {}; self._pub = {}; self._published = {}; self._b0 = None; self._plan = None; self.b0_results = {}
        _sh = getattr(type(path), "set_publication_hook", None)          # (class lookup: an inert stub path is never touched)
        if _sh is not None: _sh(path, self._on_publication)
        from . import stored_scope as _SS
        _SS.watch(store, self._on_segment_scope)          # R57 amendment 12: a stored segment persisted by ANY caller on this store invalidates before and after          # R57 amendment 11: every real append through THIS path (the wrapper, a direct RowPublication, a status emitter) invalidates first and again after
    @staticmethod
    def _report_scope_defect(rep, key, pkg, now, max_age):
        from .registry_integrity import IntegrityReport
        if type(rep) is not IntegrityReport or type(rep.subject) is not str or type(rep.creation_request_id) is not str: return "MALFORMED"      # exact types: a subclass/str with forged comparisons cannot look in-scope
        if rep.subject != key: return "SUBJECT_DIFFERS_FROM_ACCEPTED_FEATURE"
        if rep.creation_request_id != getattr(pkg, "request_id", None): return "CREATION_REQUEST_DIFFERS_FROM_PACKAGE"
        if type(rep.checked_at) is not int or type(now) is not int or type(max_age) is not int or rep.checked_at > now or now - rep.checked_at > max_age: return "NOT_CURRENT_OR_UNTIMED"
        return None
    @staticmethod
    def _snapshot_outcome(out):
        """R57 amendment 4 item 1: ONE read of every attribute of a caller-supplied outcome. Everything after this reads only the snapshot, so a property that answers differently the second time (or a mutable field) cannot change what was judged. The snapshot is UNTRUSTED metadata: it is never published from."""
        S = types.SimpleNamespace; acc = getattr(out, "accepted", None); adm = getattr(out, "admission", None); ver = getattr(out, "verification", None); crt = getattr(out, "certification", None); rpt = getattr(out, "report", None)
        h = getattr(adm, "hashes", None) if adm is not None else None
        return S(untrusted=True, stage=getattr(out, "stage", ""), rh=getattr(out, "rh", None),
                 accepted=None if acc is None else S(kind=getattr(acc, "kind", None), seq=getattr(acc, "seq", None), record_hash=getattr(acc, "record_hash", None)),
                 admission=None if adm is None else S(feature_key=getattr(adm, "feature_key", None), hashes=(tuple(h) if type(h) is list else h), subject_key=getattr(adm, "subject_key", None)),
                 verification=None if ver is None else S(result_hash=getattr(ver, "result_hash", None), status=getattr(ver, "status", None)),
                 certification=None if crt is None else S(cert_hash=getattr(crt, "cert_hash", None), status=getattr(crt, "status", None)),
                 report=copy.deepcopy(rpt) if type(rpt) is dict else rpt)
    def _supplied_outcome_defect(self, pkg, out):
        """Returns (refusal_code, None) or (None, verified_outcome). `out` is a SNAPSHOT (`_snapshot_outcome`). The verified outcome is built ONLY from independent evidence: the durable accepted record, the package-derived admission, the rebuilt safe intake report and the validated verification/certification references. Nothing the caller supplied is carried through as evidence."""
        why = self._supplied_outcome_defect_inner(pkg, out)
        return (why, None) if type(why) is str else (None, why)
    def _supplied_outcome_defect_inner(self, pkg, out):
        from ..composer.expression.manifest import Manifest
        from ..composer.expression.canonical_encoding import encode_manifest
        from ..storage.keys import artifact_key, accepted_materialization_key
        from .verification.independent_hashing import manifest_digest, materialization_digest
        from .verification.independent_encoding import enc_bytes, parse
        try:
            adm = out.admission; fk = adm.feature_key; key, version = fk.key(), fk.feature_version
            if type(key) is not str or type(version) is not str or not isinstance(getattr(pkg, "request_id", None), str) or not isinstance(getattr(pkg, "attempt_id", None), str) or not isinstance(getattr(pkg, "order_id", None), str): return "OUTCOME_MALFORMED"
            raw = encode_manifest(Manifest.from_dict(pkg.manifest)); mh = manifest_digest(raw)          # derived from the PACKAGE, not from the outcome
            if pkg.declared_manifest_hash is not None and pkg.declared_manifest_hash != mh: return "PACKAGE_DECLARED_MANIFEST_HASH_DIFFERS"
            vh = getattr(out, "rh", None)
            vobj = getattr(out, "verification", None); vref = getattr(vobj, "result_hash", None)
            if vh is None: vh = vref
            if type(vh) is not str: return "OUTCOME_VERIFICATION_REFERENCE_MISSING"
            if vobj is not None and (vref != vh or getattr(vobj, "status", None) != "PASS"): return "OUTCOME_VERIFICATION_CONTRADICTS_THE_RECORD_OR_IS_NOT_PASS"          # a verification object is relied on only when it IS the recorded receipt and says PASS
            j = self._js.journal(fk.namespace())
            rec, body = bind_accepted(j, feature_key=fk, manifest_hash=mh, attempt_id=pkg.attempt_id, claimed=out.accepted, expect=dict(verification_hash=vh, graph_hash=pkg.declared_graph_hash, program_hash=pkg.declared_program_hash))
            if type(adm.hashes) is not tuple or len(adm.hashes) != 3 or adm.hashes != (body.get("manifest_hash"), body.get("graph_hash"), body.get("program_hash")): return "OUTCOME_ADMISSION_HASHES_DIFFER_FROM_RECORD"
            cobj = getattr(out, "certification", None); cert = getattr(cobj, "cert_hash", None)
            if cobj is not None and (cert != body.get("certification_hash") or getattr(cobj, "status", None) != "CERTIFIED"): return "OUTCOME_CERTIFICATION_DIFFERS_FROM_RECORD_OR_IS_NOT_CERTIFIED"
            rpt = getattr(out, "report", None)
            if rpt is not None and type(rpt) is not dict: return "OUTCOME_REPORT_MALFORMED"
            if isinstance(rpt, dict) and rpt.get("FINAL_REPORT_HASH") != body.get("safe_intake_report_hash"): return "OUTCOME_REPORT_DIFFERS_FROM_RECORD"
            claims = getattr(self._p, "_claims", None)
            if claims is None: return "CLAIM_EVIDENCE_UNAVAILABLE"
            c = claims.claim("CLAIM:" + pkg.request_id); w = claims.consumed_record("CLAIM:" + pkg.request_id)
            if c is None or w is None or c.get("state") != "CONSUMED": return "CLAIM_NOT_CONSUMED_FOR_THIS_REQUEST"
            if c.get("request_id") != pkg.request_id or c.get("order_id") != pkg.order_id or c.get("subject_key") != adm.subject_key: return "CLAIM_REQUEST_ORDER_SUBJECT_DIFFER"
            if body.get("claim_witness") != "claims#%d:%s" % (w.seq, w.record_hash) or w.body().get("identity_ref") != key: return "CLAIM_WITNESS_DIFFERS_FROM_RECORD"
            # required durable evidence: the manifest artifact (recomputed digests via the existing read-back) and the exact materialization record, recomputed from its own bytes
            rb = read_accepted_manifest(j, self._st, fk)
            if rb.manifest_hash != mh: return "ARTIFACT_NOT_THE_PACKAGE_MANIFEST"
            g = self._st.get(artifact_key(mh))
            if g is None or g[0] != raw: return "ARTIFACT_BYTES_DIFFER_FROM_PACKAGE_MANIFEST"
            mg = self._st.get(accepted_materialization_key(body["materialization_hash"]))
            if mg is None: return "MATERIALIZATION_EVIDENCE_ABSENT"
            mrec = parse(mg[0])
            if not isinstance(mrec, dict) or enc_bytes(mrec) != mg[0] or mrec.get("materialization_hash") != body["materialization_hash"] or materialization_digest(mrec, enc_bytes) != body["materialization_hash"] or mrec.get("manifest_hash") != mh: return "MATERIALIZATION_EVIDENCE_MISMATCH"
            # R57 amendment 3 item 1: the PACKAGE itself, not only the outcome, is judged by the existing admission rules, and bound to the durable record through the safe intake report it would have produced.
            adm_fn = getattr(self._p, "admission_defect", None)
            if adm_fn is None: return "PACKAGE_ADMISSION_UNAVAILABLE"
            why0, adm0 = adm_fn(pkg)
            if why0 is not None: return why0
            if adm0.feature_key.key() != key or adm0.subject_key != adm.subject_key or adm0.hashes != adm.hashes: return "OUTCOME_ADMISSION_DIFFERS_FROM_PACKAGE_ADMISSION"
            from ..clocks import FixedClock
            from .quant_intake_adapter import build_safe_intake_report
            cands = []
            if isinstance(rpt, dict) and type(rpt.get("SAFE_INTAKE_TS")) is str: cands.append(rpt["SAFE_INTAKE_TS"])          # the timestamp is part of the hashed report: a substituted value cannot reproduce the record's hash
            cands.append(FixedClock().now_iso())
            pc = getattr(self._p, "_clock", None)
            if type(pc) is FixedClock: cands.append(pc.now_iso())
            rebuilt = None
            for ts in dict.fromkeys(cands):
                try: cand = build_safe_intake_report(pkg, adm0, clock=FixedClock(ts), verdict="ACCEPT_FOR_REGISTRY", identity_decision="NEW_CANONICAL_FEATURE", registry_ref="PROPOSED:" + key)
                except (ValueError, TypeError, KeyError, AttributeError, Refusal): continue
                if cand["FINAL_REPORT_HASH"] == body.get("safe_intake_report_hash"): rebuilt = cand; break
            if rebuilt is None: return "PACKAGE_REPORT_DIFFERS_FROM_RECORD"
            if isinstance(rpt, dict) and rpt != rebuilt: return "OUTCOME_REPORT_NOT_THE_REBUILT_REPORT"          # a supplied report whose hash matches but whose CONTENT (e.g. INTAKE_VERDICT) does not is never carried through
            return types.SimpleNamespace(untrusted=False, source="DERIVED_FROM_PACKAGE_AND_DURABLE_EVIDENCE", accepted=rec, admission=adm0, stage=_derived_stage(self._st, pkg, mh, adm0, body.get("certification_hash"), rebuilt["FINAL_REPORT_HASH"]),          # a label THIS code derives; the caller-supplied stage string is untrusted metadata and is never carried under untrusted=False
                                         
                                         verification=None if vobj is None else types.SimpleNamespace(result_hash=vh, status="PASS"), certification=None if cobj is None else types.SimpleNamespace(cert_hash=cert, status="CERTIFIED"), report=rebuilt, rh=vh)
        except Refusal as e: return e.code
        except (AttributeError, TypeError, KeyError, ValueError, IndexError): return "OUTCOME_MALFORMED"
    def accept_and_publish(self, pkg, supplied, status_token, *, sequence, now, max_age, stored_inputs=None, l2_applicability=None, research_lineage=None, lineage_expect=None, lifecycle=None, lifecycle_transition=None, registry_gate=None, accept_fn=None, status_emitter=None, emit=None):
        if l2_applicability is not None and type(l2_applicability) is not L2Applicability: raise Refusal("l2_applicability", code="COMPOSITION_L2_APPLICABILITY_INVALID")
        r = CompositionResult("STARTED")
        if isinstance(stored_inputs, dict) and "bindings" in stored_inputs:          # R57 amendment 5 item 1: ONE detached binding map for persist, verify and the registered maintenance basis (a callback can no longer change what a later step binds)
            _sb = SV.SI.snap_bindings(stored_inputs["bindings"])
            if _sb is not None: stored_inputs = dict(stored_inputs, bindings=_sb)
        if research_lineage is not None:                                     # R40: the attempt checked is the one the PACKAGE actually records (never a caller-chosen known id); family/battery/input lineage must match a caller-supplied expectation (no universal family vocabulary is defined here)
            if not (type(lineage_expect) is tuple and len(lineage_expect) == 3 and all(type(x) is str and x for x in lineage_expect)): r.status = "HELD_ATTEMPT_LINEAGE_EXPECTATION_UNBOUND"; return r.log("attempt_lineage", "HELD", "lineage_expect=(family, battery, input_hash) must be supplied with research_lineage")
            att = research_lineage.attempt(getattr(pkg, "attempt_id", None))
            if att is None: r.status = "ATTEMPT_UNRESOLVED"; return r.log("attempt_lineage", "REFUSED", "the package's own attempt id is not held by the research ledger")
            if not all(type(v) is str for v in (att["family"], att["battery"], att["input_hash"])) or (att["family"], att["battery"], att["input_hash"]) != lineage_expect: r.status = "ATTEMPT_LINEAGE_MISMATCH"; return r.log("attempt_lineage", "REFUSED", "family/battery/input lineage differs from the expectation")
        elif lineage_expect is not None: r.status = "HELD_ATTEMPT_LINEAGE_INPUT_INCOMPLETE"; return r.log("attempt_lineage", "HELD", "lineage_expect without research_lineage")
        if accept_fn is not None:
            pkg = copy.deepcopy(pkg)                 # R57 amendment 3 item 1: SNAPSHOT before the callback; everything after judges and publishes this snapshot, and the callback gets its own throwaway copy
            raw_out = accept_fn(copy.deepcopy(pkg)); r.untrusted_supplied = raw_out
            try: out = self._snapshot_outcome(raw_out)          # R57 amendment 4 item 1: the supplied outcome is read EXACTLY ONCE
            except Exception: out = None
            r.outcome = out
            if out is None: r.status = "ACCEPTED_RECORD_NOT_BOUND"; return r.log("accept", "REFUSED", "OUTCOME_UNREADABLE")
            if getattr(out.accepted, "kind", None) != "CANONICAL_ACCEPTED": r.status = "NOT_ACCEPTED"; return r.log("accept", "REFUSED", str(out.stage))
            why, verified = self._supplied_outcome_defect(pkg, out)
            if why is not None: r.status = "ACCEPTED_RECORD_NOT_BOUND"; return r.log("accept", "REFUSED", why)
            out = r.outcome = verified          # from here on ONLY the independently verified basis (package-derived admission, durable record, rebuilt report) is used: one publication basis throughout
        else:
            out = self._p.run(pkg); r.outcome = out
            if getattr(getattr(out, "accepted", None), "kind", None) != "CANONICAL_ACCEPTED": r.status = "NOT_ACCEPTED"; return r.log("accept", "REFUSED", str(getattr(out, "stage", "")))
        fk = out.admission.feature_key; r.feature_key = fk; key = fk.key()
        r.log("accept", "OK", out.accepted.kind)
        j = self._js.journal(fk.namespace())
        od = self._bind_owner(fk)
        if od is not None: r.status = "HELD_OWNER_BINDING_" + od; return r.log("owner_binding", "HELD", od)          # R57 amendment 11: the Core and THIS feature store must share one durable owner nonce before anything is published
        self._sync_population(fk, request=False)          # R57 amendment 12: the Core's population witness starts from what the side journal holds at acceptance
        if research_lineage is not None:
            try: rec_att = dict(read_accepted_manifest(j, self._st, fk).recorded_lineage).get("attempt_id")
            except Refusal as e: rec_att = None
            if rec_att != pkg.attempt_id: r.status = "ATTEMPT_RECORD_MISMATCH"; return r.log("attempt_lineage", "REFUSED", "the accepted record's recorded attempt id differs from the package's")      # not published
        for up in self._up.get(key, ()): self._core.declare_dependency(key, up)
        r.log("dependencies", "OK", ",".join(self._up.get(key, ())))
        token = SV._block_during_evaluation(self._core, key)          # R57 amendment 7: ONE durable evaluation token BEFORE the first read; the prototype recomputation below is NOT recorded on its own (no interim promotable Health record can exist or replay), and only the final stored-value / absent / admitted-scope record, conditional on this token, can promote
        res, state = RV.reverify_accepted(self._core, journal=j, store=self._st, feature_key=fk, now=now, max_age=max_age, record=False, token=token); r.reverification = res; r.log("reverify_l1_l2_recomputation", res.status, state)
        l2_ok = [True]
        def absent(why):          # R39: a REQUIRED (or unbound=HELD) stored-value comparison that is absent is UNAVAILABLE - the prototype recomputation above is NOT a stored-value PASS and must not mask it
            SV._require_same_class(self._core, j, self._st); l1 = RV.split_levels(res)[0]
            self._core.require_coverage(key, "L2")          # R57 amendment 8: a REQUIRED (or unresolved = HELD) L2 is a DURABLE fact about the subject; no later writer, restart or fresh token can complete it with the prototype PASS alone
            digest = domain_hash("SALIX_STORED_VALUE_L2_ABSENT_V1", canonical_bytes({"overall": "UNAVAILABLE", "reason": why, "l1": l1, "l2": "UNAVAILABLE"}))
            self._core.record_verification(key, fk.feature_version, "REQUIRED", "UNAVAILABLE", l1, now, max_age, SV.VERIFIER_ID, digest, token=token)
            r.stored_values = {"overall": "UNAVAILABLE", "reason": why, "l1": l1, "l2": "UNAVAILABLE", "stored_values_compared": False, "result_digest": digest}; r.l2_scope = {"scope_ref": getattr(l2_applicability, "scope_ref", None), "contract_ref": getattr(l2_applicability, "contract_ref", None), "required": True if l2_applicability is not None else None}; r.log("stored_values_l2", "UNAVAILABLE", why); l2_ok[0] = False
        if stored_inputs is not None:
            try: SV.persist_stored_values(journal=j, store=self._st, feature_key=fk, **stored_inputs)
            except Refusal as e:
                if e.code == "STORED_VALUES_CLASS_MISMATCH": raise
                absent("STORED_VALUES_NOT_PERSISTABLE:" + e.code); stored_inputs = None                           # source unusable/unavailable at write time => UNAVAILABLE in the Core, never the prototype PASS
            if stored_inputs is not None:
                try: sv = SV.record_stored_value_maintenance(self._core, journal=j, store=self._st, feature_key=fk, now=now, max_age=max_age, token=token, **stored_inputs)
                except Refusal as e:
                    if e.code != "VERIFICATION_SUPERSEDED": raise
                    sv = {"overall": "UNAVAILABLE", "reason": "VERIFICATION_SUPERSEDED", "l1": RV.split_levels(res)[0], "l2": "UNAVAILABLE", "stored_values_compared": False, "result_digest": None}          # a newer evaluation owns the subject: this one records nothing and is never a PASS
                r.stored_values = sv; r.log("stored_values_l2", sv["overall"], sv["reason"]); l2_ok[0] = sv["l2"] == "PASS"
        elif l2_applicability is not None and not l2_applicability.required:   # R40: a flag is not a governed definition: the supplied scope must RESOLVE (exact feature/version/contract, admitted, current, unrevoked) or the L2 is UNAVAILABLE
            sstate, swhy, proof = L2S.adjudicate(self._l2r, l2_applicability.scope_ref, l2_applicability.contract_ref, key, fk.feature_version, token, res.result_hash)
            if sstate == "NOT_REQUIRED_ADMITTED": r.l2_scope = {"scope_ref": l2_applicability.scope_ref, "contract_ref": l2_applicability.contract_ref, "required": False, "resolved": True}; r.log("stored_values_l2", "NOT_REQUIRED_PER_RESOLVED_ADMITTED_SCOPE", l2_applicability.scope_ref)
            if sstate == "NOT_REQUIRED_ADMITTED":
                self._core.require_coverage(key, "L2"); self._core.note_l2_basis(key, l2_applicability.scope_ref, l2_applicability.contract_ref)          # R57 amendment 10: the exemption is a DURABLE fact with its applicability basis; every later fresh promotion must re-resolve it
                try: RV.record_accepted_result(self._core, res, fk, now, max_age, token, exemption=proof)          # the prototype result is the Health evidence ONLY here (admitted not-required scope), and only for the LATEST evaluation
                except Refusal as e:
                    if e.code != "VERIFICATION_SUPERSEDED": raise
                    l2_ok[0] = False; r.log("stored_values_l2", "UNAVAILABLE", "VERIFICATION_SUPERSEDED")
            else: absent(swhy if sstate == "UNAVAILABLE" else "STORED_VALUES_REQUIRED_BUT_NOT_SUPPLIED")
        else: absent("STORED_VALUES_REQUIRED_BUT_NOT_SUPPLIED" if l2_applicability is not None else "L2_APPLICABILITY_UNBOUND_HELD")
        if registry_gate is not None:                                        # R40: the integrated Registry-377 checker; anything but CHECKS_PASS_FACTS_ONLY holds publication (acceptance is not undone; nothing is guessed)
            rep = registry_gate(key, fk)
            why = self._report_scope_defect(rep, key, pkg, now, max_age)          # R42: a report for another subject/version/request, or one with no usable timestamp, is never accepted as THIS feature's integrity
            if why is not None: r.status = "HELD_REGISTRY_REPORT_SCOPE_" + why; return r.log("registry_integrity", "SCOPE_REFUSED", why)
            r.log("registry_integrity", rep.overall, ",".join("%s:%s" % (f.check, f.state) for f in rep.findings))
            if rep.overall != "CHECKS_PASS_FACTS_ONLY": r.status = "HELD_REGISTRY_INTEGRITY_" + rep.overall; return r
        if status_emitter is not None:                                       # R50: the OWNING status emitter replaces the bare path.commit: committed lifecycle record -> A1 status event + s25 audit evidence -> ONE SIM_STATUS_FACT append. The mapping/boundary evidence/audit fields are SUPPLIED; unbound => HELD and nothing is published
            if getattr(status_emitter, "_path", None) is not self._path or status_token is not None or not isinstance(emit, dict): r.status = "HELD_STATUS_EMIT_INPUT"; return r.log("status_emit", "HELD", "emitter must wrap THIS path, status_token must be None (the mapping is the emitter's), emit={boundary_evidence, context_known[, audit_fields]} must be supplied")
            try: em = status_emitter.emit(fk, supplied, sequence=sequence, **emit)
            except Refusal as e: r.status = "HELD_STATUS_EMIT_" + e.code; return r.log("status_emit", "HELD" if e.code.endswith("_HELD") or e.code.startswith("STATUS_EVENT_FIELD") else "REFUSED", e.code)
            r.status_event, r.audit = em["status_event"], em["audit"]; r.log("status_emit", "REPLAY" if em["replay"] else "EMITTED", "audit_complete=%s" % em["audit"]["complete"])
        else: self._path.commit(fk, supplied, status_token, sequence=sequence)
        r.projection = self._path.status_projection(); self.gateway = self._gf(r.projection); r.published_rows = self._path.feed(self.gateway); r.log("committed_status_and_rows", "OK", "rows=%d" % r.published_rows)
        if lifecycle_transition is not None or lifecycle is not None:        # R39: the ACTUAL LifecycleFramework.apply call, only when BOTH a framework and an explicit transition are supplied; an unbound policy is HELD, never a guessed state
            if lifecycle is None or lifecycle_transition is None: r.log("lifecycle", "HELD", "COMPOSITION_LIFECYCLE_INPUT_INCOMPLETE")
            else:
                try: rec = lifecycle.apply(key, *lifecycle_transition); r.log("lifecycle", "APPLIED" if rec is not None else "IDEMPOTENT_NOOP", lifecycle_transition[0])
                except Refusal as e: r.log("lifecycle", "HELD" if e.code in ("LIFECYCLE_POLICY_HELD", "LIFECYCLE_EVIDENCE_CHECK_HELD") else "REFUSED", e.code)
        r.status = "PUBLISHED_SIMULATION" if l2_ok[0] else "PUBLISHED_SIMULATION_L2_NOT_PASS"
        self._published[key] = r                                                                                                      # R54: the result THIS Composition published for this subject (delivery selects health only through it)
        if stored_inputs is not None and callable(stored_inputs.get("fetch")) and callable(stored_inputs.get("series_hash")): self._pub[key] = (r, r.status, stored_inputs["fetch"], stored_inputs["series_hash"])           # R53: the OWNING registration basis: THIS Composition accepted, persisted and published this feature with exactly these stored-value inputs
        return r
    def register_stored_maintenance(self, result, stored_inputs=None):
        """R53 owning connection: `stored_values.run_stored_value_pass` had no caller in the assembly. A `StoredBinding` is registered ONLY for a result THIS Composition itself accepted, persisted stored values for and published (`accept_and_publish` records the basis privately: the result object, its status at that moment and the exact fetch/series_hash callables used). The caller-mutable `result.status` label and a result from another Composition are NOT evidence; the stored basis is. The fetch/series_hash used by the pass are the acceptance inputs (a caller may repeat them, any different callable refuses). Same-class preflight; idempotent.
        Limit (honest): identity of the callables is object identity, not proof the fetched bytes are unchanged since acceptance (the pass re-fetches and re-hashes every stored segment for that)."""
        fk = getattr(result, "feature_key", None); basis = self._pub.get(fk.key()) if fk is not None else None
        if basis is None or basis[0] is not result: raise Refusal(getattr(result, "status", None), code="COMPOSITION_MAINTENANCE_NOT_PUBLISHED")
        _r, _st, fetch, sh = basis
        if stored_inputs is not None and not (isinstance(stored_inputs, dict) and stored_inputs.get("fetch") is fetch and stored_inputs.get("series_hash") is sh): raise Refusal(fk.key(), code="COMPOSITION_MAINTENANCE_INPUT_NOT_THE_ACCEPTANCE_INPUT")
        j = self._js.journal(fk.namespace()); SV._require_same_class(self._core, j, self._st)
        from . import row_maintenance as RM
        sb = SV.StoredBinding(j, self._st, fk, fetch, sh); prev = self._sv.get(fk.key())
        if isinstance(prev, RM.RowBinding): b = dataclasses.replace(prev, segments=sb)          # R57 amendment 7: registration ORDER and repeats never drop a required part: the row route keeps its rows and gains the segments
        else: b = sb
        self._hold_unprovable(fk)          # R57 amendment 13: an unprovable owning acceptance holds at registration
        self._sync_scope(fk)          # R57 amendment 12: a segment written by a process this one never heard supersedes the earlier verdict at registration
        self._sv[fk.key()] = b; return b
    def register_row_maintenance(self, result, profile):
        """R53 generic per-ROW L2 over THIS feature's stored rows (`row_maintenance`): a `RowBinding` is registered only for a result this Composition published; it reuses the committed row store, the ROW_ACCEPTED journals and a SUPPLIED independent-verifier profile (absent/incomplete => the maintenance result is UNAVAILABLE/NOT_HEALTHY, never PASS). When the feature also has a feature-version StoredBinding the two are combined WORST-OF in one Core record. No cadence/calendar; the profile instance is not appointed here."""
        from . import row_maintenance as RM
        from .materialization import row_store as RS
        fk = getattr(result, "feature_key", None)
        if fk is None or self._published.get(fk.key()) is not result: raise Refusal(getattr(fk, "key", lambda: None)(), code="COMPOSITION_RESULT_NOT_THIS_PUBLICATION")
        tables = profile.get("tables") if isinstance(profile, dict) else None
        j = self._js.journal(fk.namespace()); SV._require_same_class(self._core, j, self._st)
        rows = RS.PendingRowStore(self._st, tables) if tables is not None else None
        self._hold_unprovable(fk)          # R57 amendment 13
        self._sync_population(fk)
        prev = self._sv.get(fk.key()); seg = prev.segments if isinstance(prev, RM.RowBinding) else prev
        b = RM.RowBinding(self._js, rows, self._st, fk, profile if (rows is not None and RM._profile_ok(profile)) else None, seg, self._published_feature_ids(fk), self._published_origins(fk)); self._sv[fk.key()] = b; return b
    def _bind_owner(self, fk):
        """Writes the owning store's nonce once (put_if_absent) and notes the SAME value in the Core for this subject (first wins). A subject whose Core already holds a DIFFERENT nonce (another store) is refused. Returns None or a code."""
        import os
        from . import row_maintenance as RM
        try:
            self._st.put_if_absent(RM.OWNER_KEY, os.urandom(16).hex().encode("ascii")); g = self._st.get(RM.OWNER_KEY)
            if g is None: return "OWNER_NONCE_UNREADABLE"
            self._core.note_owner(fk.key(), g[0].decode("ascii"))
        except Refusal as e: return e.code
        return None
    def _on_publication(self, phase, feature_key):
        """BEFORE and AFTER each real side-journal append (never for an exact replay or a refusal): a verdict earned for the earlier published/accepted population is never proof for the new one, whichever caller commits. Only subjects that already REQUIRE rows are touched."""
        k = feature_key.key()
        if "ROWS" in self._core.required_coverage(k): self._core.request_reverification(k, "ROW_PUBLISHED")
        if phase == "AFTER": self._sync_population(feature_key, request=False)
    def _on_segment_scope(self, phase, feature_key):
        """BEFORE and AFTER a real NEW stored-segment write on this store: a verdict earned for the earlier segment population is never proof for the grown one. Only subjects that already REQUIRE their stored segments are invalidated; a first persist at acceptance is not."""
        k = feature_key.key()
        if "SEGMENTS" in self._core.required_coverage(k): self._core.request_reverification(k, "SEGMENT_SCOPE_GROWTH")
    def _sync_scope(self, fk):
        """Durable fallback for a writer this process never heard (another process, a crash between write and announcement): when the store's known-segment ledger holds a key the Core never observed for a subject that requires its segments, the earlier verdict is superseded."""
        from . import stored_scope as SS
        try:
            k = fk.key()
            if "SEGMENTS" not in self._core.required_coverage(k): return
            mh = RV.accepted_as_found(self._js.journal(fk.namespace()), self._st, fk)[0]["materialization_hash"]; led, _e = SS.read_ledger(self._st, mh)
            if led is None or led - set(self._core.known_scope_keys(k)): self._core.request_reverification(k, "SEGMENT_SCOPE_GROWTH")
        except Refusal: raise
        except Exception: self._core.request_reverification(fk.key(), "SEGMENT_SCOPE_GROWTH")          # unreadable scope: fail closed
    def _pop_fingerprint(self, fk):
        import hashlib
        try: o = sorted((str(x.get("row_content_hash")), str(x.get("row_accepted_seq")), str(x.get("row_accepted_hash"))) for x in self._published_origins(fk)())
        except Exception: return "UNREADABLE"
        return hashlib.sha256(json.dumps(o).encode()).hexdigest()
    def _sync_population(self, fk, request=True):
        """The Core's durable witness of the published-row population is compared with the side journal; a difference (a publication this process never heard) supersedes the earlier verdict for a ROWS-requiring subject, then the witness is brought up to date."""
        k = fk.key(); ph = self._pop_fingerprint(fk); cur = self._core.population(k)
        if cur != ph:
            if request and "ROWS" in self._core.required_coverage(k) and cur is not None: self._core.request_reverification(k, "ROW_PUBLISHED")
            if ph != "UNREADABLE": self._core.note_population(k, ph)
    def _owning_unprovable(self, fk):
        """R57 amendment 13: "" when this feature version's published rows are all provable from the OWNING row journals (or it has none); else a code. A journal whose referenced record, internal record or first record cannot be read is unprovable, not absent."""
        from . import row_maintenance as RM
        try: origins = self._published_origins(fk)()
        except Exception as e: return "PUBLISHED_ROW_ORIGINS_UNREADABLE:" + type(e).__name__
        if not origins: return ""
        try: _bad, why = RM.origin_defects(self._js, self._st, origins)
        except Exception as e: return "OWNING_ACCEPTANCE_UNREADABLE:" + type(e).__name__
        return why
    def _hold_unprovable(self, fk):
        """Durable HARD request (once, not per call) when the REQUIRED owning acceptance of the published rows cannot be proven. Health stays UNKNOWN for every Core instance and consumer until a genuine verification records past it; no time, policy or health value is invented."""
        k = fk.key()
        if self._owning_unprovable(fk) and not self._core.hold_is_latest(k): self._core.request_reverification(k, "OWNING_ACCEPTANCE_UNPROVABLE")
    def _use_sync(self, fk):
        """Durable comparison at USE (each delivery): a subject whose Health is still standing is re-checked against what the store and the side journal hold NOW (a writer or an interrupted announcement this process never heard; an owning acceptance that became unreadable). A subject already awaiting a verification has nothing left to supersede."""
        if self._core.awaiting(fk.key()): return
        self._sync_scope(fk)
        if "ROWS" in self._core.required_coverage(fk.key()): self._sync_population(fk)
        self._hold_unprovable(fk)
    def _published_origins(self, fk):
        """() -> [{row_content_hash,row_accepted_seq,row_accepted_hash}] cited by THIS feature version's published rows (read from its side journal at call time)."""
        path = self._path; spec = path._spec; vern = spec["mv"][1]
        def origins():
            h = path._sj.head(); out = []
            for r in (path._sj.read_from(1) if h.seq else []):
                bd = json.loads(r.body_json); o = bd.get("origin")
                if bd.get(vern) == fk.feature_version and isinstance(o, dict) and "row_content_hash" in o: out.append(dict(o))
            return out
        return origins
    def _published_defect(self, fk, strict=True):
        """None, or a code: a published row whose origin is not the OWNING row journal's accepted record (or whose owning population cannot be proven)."""
        from . import row_maintenance as RM
        try: bad, why = RM.origin_defects(self._js, self._st, self._published_origins(fk)())
        except Exception as e: return "PUBLISHED_ROW_ORIGINS_UNREADABLE:" + type(e).__name__
        if why: return why if strict else None          # an UNPROVABLE owning population: a mutation path (strict) refuses; recovery (non-strict) leaves it to the owning integrity checks of the consume/maintenance paths, which refuse or hold on the same unreadable journal
        return next(iter(bad.values()), None)
    def _published_feature_ids(self, fk):
        """Source-bound identity: the byte feature_ids this feature's OWN publication path has published rows under (read from its side journal at call time, for this feature version)."""
        path = self._path; spec = path._spec; fidn, vern = spec["mv"][0], spec["mv"][1]
        def ids():
            h = path._sj.head(); out = set()
            for r in (path._sj.read_from(1) if h.seq else []):
                bd = json.loads(r.body_json)
                if bd.get(vern) == fk.feature_version and isinstance(bd.get(fidn), str): out.add(bytes.fromhex(bd[fidn]))
            return out
        return ids
    def run_maintenance(self, events=(), *, now, max_age, max_items, subjects=None):
        """One bounded all-segment L2 pass over the registered subjects through the existing `run_stored_value_pass` (Core due-ness UNION supplied (subject, trigger) events; no daemon/cadence here). Results are recorded in the SAME Core the Gateway reads health from, so a failing/unavailable segment makes later delivery NON_DELIVERY."""
        out = SV.run_stored_value_pass(self._core, dict(self._sv), sorted(self._sv) if subjects is None else list(subjects), events, now=now, max_age=max_age, max_items=max_items, plan_of=self._plan)
        self._emit_b0(out); return out
    def register_scheduler(self, plan_of):
        """OPTIONAL SUPPLIED selection port (`coordination.scheduler.SubjectPlanner` or any callable work-dict -> ordered subject list). Absent = legacy lexicographic order unchanged. Present: the SAME due/event union, validated to the exact population before any Core/B0 effect; a refusal leaves Core and B0 untouched. Not scheduler qualification."""
        if plan_of is not None and not callable(plan_of): raise Refusal("plan_of", code="COMPOSITION_SCHEDULER_PORT_INVALID")
        self._plan = plan_of
    def register_b0_producer(self, producer):
        """OPTIONAL SUPPLIED Master Health B0 producer port (`health.b0_producer.B0Producer`). Absent = HELD: maintenance runs exactly as before and emits nothing. Present: after a maintenance pass each processed ROW-bound subject's OWN fact (the same
        `row_maintenance.verify_stored_rows` over the owning journals, read as found) is offered to the producer as evidence; a refusal is RECORDED in `b0_results` and never changes the maintenance outcome, the Core Health record or any delivery (BLOCK != CONTROL; no second authority)."""
        if producer is not None and not callable(getattr(producer, "produce", None)): raise Refusal("producer", code="COMPOSITION_B0_PRODUCER_INVALID")
        self._b0 = producer
    def _emit_b0(self, out):
        if self._b0 is None: return
        from . import row_maintenance as RM
        from ..health import adapters as AD
        for x in out:
            sub, outcome = x[0], x[2]; b = self._sv.get(sub)
            if not isinstance(b, RM.RowBinding) or outcome not in ("VERIFIED", "RECORDED_NOT_PASS"): continue
            fk = b.feature_key; reread = lambda b=b, fk=fk: AD.from_row_maintenance(RM.verify_stored_rows(b), fk, "row_maintenance:" + fk.key())
            try: r = self._b0.produce(reread, expected_subject=AD._subject(fk)); self.b0_results[sub] = ("PRODUCED", r["committed"], r["envelope"]["HEALTH_EVENT_ID"])
            except Refusal as e: self.b0_results[sub] = ("REFUSED", e.code, None)
    def publish_accepted_row(self, result, row_publication, row_hash, token, **supplied):
        """R53 per-ROW publication through THIS Composition: `result` must be the very object this Composition published/recovered for the subject, `row_publication` must be bound to THIS path, and the row must already be ACCEPTED (RowPublication refuses otherwise). One SIM_STATUS_FACT is
        derived from the accepted row (never from the caller); the projection must remain authoritative, then the Gateway is rebuilt from the committed side journal (its final store is durable) and the SAME result object is refreshed so delivery keeps its identity guard. SIMULATION; no per-row A1 event; clears nothing."""
        fk = getattr(result, "feature_key", None)
        if fk is None or self._published.get(fk.key()) is not result: raise Refusal(getattr(fk, "key", lambda: None)(), code="COMPOSITION_RESULT_NOT_THIS_PUBLICATION")
        if getattr(row_publication, "_path", None) is not self._path: raise Refusal("row_publication", code="COMPOSITION_ROW_PUBLICATION_FOREIGN_PATH")
        rec = row_publication.publish(fk, row_hash, token, **supplied)
        proj = self._path.status_projection()
        if not proj.authoritative: raise Refusal(fk.key(), code="COMPOSITION_ROW_PROJECTION_NOT_AUTHORITATIVE")
        gw = self._gf(proj); fs = getattr(gw, "final_store", None)
        if fs is not None and hasattr(fs, "recover"): fs.recover()
        why = self._published_defect(fk)
        if why: raise Refusal(fk.key(), code="COMPOSITION_PUBLISHED_ROW_ORIGIN_NOT_OWNER_ACCEPTED:" + why)          # R57 amendment 11: before the feed, every published row must cite the OWNING acceptance
        self.gateway = gw; result.projection = proj; result.published_rows = self._path.feed(gw); result.log("row_published", "OK", "row=%s rows=%d" % (row_hash[:12], result.published_rows)); return rec

    def recover_publication(self, feature_key, *, stored_inputs=None):
        """R54 cold recovery of THIS Composition's owning connection after a restart: nothing is taken from memory. The feature must (a) still have its committed CANONICAL_ACCEPTED manifest in the owning feature journal (`read_accepted_manifest`), and (b) hold at least one committed status record in the (rebuilt) publication path whose source guard still matches the owning HEAD; a NEW Gateway is built from the path's committed projection, its durable final store is recovered (stored consumer-local outcomes and identities are authoritative, never re-evaluated), and the committed rows are fed. The result is labelled RECOVERED_PUBLISHED_SIMULATION; it does NOT restore the L2/stored-value basis unless `stored_inputs` is supplied AND the all-segment verification finds stored segments (a basis is never recreated from a caller label). Health/ancestry live in the Core journal (a new Core over the same journal)."""
        key = feature_key.key(); j = self._js.journal(feature_key.namespace())
        try: read_accepted_manifest(j, self._st, feature_key)
        except Refusal as e: raise Refusal(key, code="COMPOSITION_RECOVERY_NO_ACCEPTED_RECORD:" + e.code)
        from . import row_maintenance as RM
        od = RM.owner_defect(self._core, key, self._st)
        if od: raise Refusal(key, code="COMPOSITION_RECOVERY_" + od)          # R57 amendment 11: this store must be the one the Core's durable owner nonce names (a reopened handle of the same store passes; another store never does)
        self._sync_scope(feature_key); self._sync_population(feature_key)          # R57 amendment 12: a writer this process never heard supersedes the earlier verdict before anything is fed
        self._hold_unprovable(feature_key)          # R57 amendment 13: a REQUIRED owning acceptance that cannot be proven holds BEFORE any observation or feed (durable HARD request: restored bytes alone never lift it, a bare observation never re-asserts across it; only a genuine verification does)
        if not any(b.get("feature_key") == key for b in self._path.records()): raise Refusal(key, code="COMPOSITION_RECOVERY_NO_COMMITTED_STATUS")
        if not self._path.source_current(): raise Refusal(key, code="COMPOSITION_RECOVERY_SOURCE_HEAD_ADVANCED")
        r = CompositionResult("RECOVERED_PUBLISHED_SIMULATION", feature_key=feature_key); v = None
        if stored_inputs is not None:          # R57 amendment 6 item 2: supplied evidence is either absent (None: nothing is observed) or COMPLETE; an incomplete/malformed supplied dict is refused, never silently treated as absent
            if not (type(stored_inputs) is dict and callable(stored_inputs.get("fetch")) and callable(stored_inputs.get("series_hash"))): raise Refusal(key, code="COMPOSITION_RECOVERY_STORED_INPUTS_MALFORMED")
            with _RECOVERY_LOCK:
                self._recovering = getattr(self, "_recovering", set())
                if key in self._recovering: raise Refusal(key, code="COMPOSITION_RECOVERY_IN_PROGRESS")          # R57 amendment 7: ONE recovery per key per instance at a time (a nested or overlapping second one is refused, never interleaved)
                self._recovering.add(key)
            try:
                token = SV._block_during_evaluation(self._core, key, "RECOVERY_OBSERVATION")          # R57 amendment 7: the durable request comes BEFORE any source callback, so ANY other Composition / Core instance on the same journal (and a crash or restart here) sees the subject UNKNOWN for the whole verification: no instance binds new FW or ML work through an earlier result while a recovery is observing. No time is recorded or invented: a verified observation only re-asserts the earlier Health evidence unchanged (`reaffirm_health`)
                try: v = SV.verify_all_stored_segments(journal=j, store=self._st, feature_key=feature_key, fetch=stored_inputs["fetch"], series_hash=stored_inputs["series_hash"], anchor=self._core.known_scope_keys(key))          # BEFORE anything is published: a re-entrant source callback has no result to consume through
                except Exception as e: v = {"overall": "UNAVAILABLE", "reason": "RECOVERY_VERIFICATION_RAISED:" + type(e).__name__, "segments": {}, "unverified_keys": [], "materialization_hash": None}
                r.recovery_verification = v
                if v.get("by_key"): SV._observe_scope(self._core, feature_key, v)          # R57 amendment 8: what the observation saw joins the Core's own anchor
                if v["overall"].startswith("VERIFIED"):
                    try: restored = self._core.reaffirm_health(key, token, covers=("SEGMENTS",))
                    except Exception: restored = False
                    r.recovery_health_reaffirmed = restored
                else:
                    # a REQUIRED L2 observed FAILED or UNAVAILABLE keeps new dependent work blocked through the EXISTING durable Core reverification request (health UNKNOWN for FW and ML, across restarts, until a valid verification is recorded). No time, policy or health value is invented here.
                    self._core.request_reverification(key, "STALE" if v["overall"] == "FAIL" else "ABSENT")
            finally: self._recovering.discard(key)
        proj = self._path.status_projection(); gw = self._gf(proj); fs = getattr(gw, "final_store", None)
        if fs is not None and hasattr(fs, "recover"): fs.recover()
        why = self._published_defect(feature_key, strict=False)          # after the existing owning checks (a missing/corrupt owning record still surfaces as its own IntegrityFailure first)
        if why: raise Refusal(key, code="COMPOSITION_RECOVERY_PUBLISHED_ROW_ORIGIN_NOT_OWNER_ACCEPTED:" + why)
        self.gateway = gw; r.projection = proj; r.published_rows = self._path.feed(gw); r.log("recovered_committed_status_and_rows", "OK", "rows=%d" % r.published_rows); self._published[key] = r
        if v is not None:
            if not v["overall"].startswith("VERIFIED"): r.log("stored_basis", "RECOVERY_OBSERVED_NOT_VERIFIED_DEPENDENT_WORK_BLOCKED", v["overall"] + ":" + str(v.get("reason", "")))
            if v["segments"]: self._pub[key] = (r, r.status, stored_inputs["fetch"], stored_inputs["series_hash"]); r.log("stored_basis", "RESTORED_FROM_STORED_SEGMENTS", v["overall"])
            else: r.log("stored_basis", "NOT_RESTORED", v["reason"])
        return r
    def _owning_subject(self, result, entry, binding):
        """R54: delivery selects Core health from the RESULT's feature key, and a result is a caller-held mutable object. The result must be the very object this Composition published for that subject, and the requested entry and health binding must name that subject's feature id/version; otherwise refuse (the Gateway's HEALTH_BINDING_MISMATCH is a second, independent check, not the only one)."""
        fk = result.feature_key
        if fk.key() in getattr(self, "_recovering", ()): raise Refusal(fk.key(), code="COMPOSITION_RECOVERY_IN_PROGRESS")          # R57 amendment 6: no consumer through ANY earlier result while this Composition verifies a recovery
        if self._published.get(fk.key()) is not result: raise Refusal(fk.key(), code="COMPOSITION_RESULT_NOT_THIS_PUBLICATION")
        if getattr(binding, "feature_id", None) != getattr(entry, "feature_id", object()) or getattr(binding, "feature_version", None) != fk.feature_version or getattr(entry, "feature_version", None) != fk.feature_version: raise Refusal(fk.key(), code="COMPOSITION_ENTRY_BINDING_SUBJECT_MISMATCH")
        return fk
    def outcome_desk(self):
        """R54: the generic H3 REQUEST->RETURN desk (`fw/outcome_desk.OutcomeSeriesDesk`) bound to THIS composition's own Gateway, so an H1 record correlates only with identities this Gateway's durable final store issued (a rebuilt Composition re-hydrates them). Carries identities only; FW payload fields, H3 authorization inputs and the CBID source stay caller-supplied/held; every return is `delivered=False`."""
        if self.gateway is None: raise Refusal("not published", code="COMPOSITION_NOT_PUBLISHED")
        d = getattr(self, "_desk", None)
        if d is None or getattr(d, "_g", None) is not self.gateway:
            from ..fw.outcome_desk import OutcomeSeriesDesk
            d = self._desk = OutcomeSeriesDesk(self.gateway)
        return d
    def fw_association(self):
        """R54: the generic Tracker-owned FW request/return ASSOCIATION ledger (`fw/association.FwAssociation`) over THIS composition's own Gateway final store (identities only; return payload fields stay UNBOUND/held; returns are in-memory per Composition, so a rebuilt Composition starts with none - a durable return ledger is an ownership decision, not built)."""
        if self.gateway is None: raise Refusal("not published", code="COMPOSITION_NOT_PUBLISHED")
        a = getattr(self, "_fwa", None)
        if a is None or getattr(a, "_store", None) is not self.gateway.final_store:
            from ..fw.association import FwAssociation
            a = self._fwa = FwAssociation(self.gateway.final_store)
        return a
    def deliver(self, request_id, identity, entry, instrument_id, timeframe_id, step_index, event_time, result: CompositionResult, *, binding, now, ref, resolved_at, tables, health=None, consumer_manifest_id=None, snapshot=None, carried_evidence_sink=None, request_basis=None, data_vintage_mode=None, intent=None, consumer_h1=None, parent_settlement=None):
        """Gateway resolution for ONE FW window under the composed Core Health. Returns the Binding after the FW verified receive; a non-delivery raises `NON_DELIVERY`. Optional `health` (health.impact_supplier) adds the consumer-closure carried-upstream check BEFORE resolution; omitted => only the Core ancestry check applies (named in closeout 27)."""
        if self.gateway is None or result.feature_key is None: raise Refusal("not published", code="COMPOSITION_NOT_PUBLISHED")
        fk = self._owning_subject(result, entry, binding); self._use_sync(fk)                   # R57 amendment 13: durable comparison at USE (R56: the EXISTING exact-publication/subject guard runs BEFORE the supplier and any evidence sink (a refused request emits no carried-evidence record)
        if carried_evidence_sink is not None and not self._core.subject_associated(fk.key(), binding): raise Refusal(fk.key(), code="COMPOSITION_SUBJECT_ASSOCIATION_UNBOUND")      # R56 (opted-in only): the Core's EXISTING caller-asserted subject association must hold BEFORE any supplier/sink effect; legacy callers are unchanged (gateway_health still holds an unassociated binding)
        if carried_evidence_sink is not None and health is None: raise Refusal("no carried decision to record", code="CARRIED_EVIDENCE_REQUIRES_HEALTH_SUPPLIER_HELD")
        def _dependency_work():                                              # BATCH 103 item 3: the impact decision, the carried-evidence record and Core `gateway_health` are DEPENDENCY/Health work: the Gateway runs this ONLY for a timely window it is about to evaluate (at/after T). A stored final decision (retry), a pending window before T and a late identity never reach it. The subject guard and the opted-in association check above stay BEFORE any of it.
            if health is not None:                                               # R49: the SAME supplier/relations as the ML path; requiredness derives from `entry`; the FW consumer manifest id is caller-named but must exist in the supplier's governed registry with kind FW
                use, _imp = health.decide(consumer_manifest_id, "FW", entry)
                if carried_evidence_sink is not None:                            # R56 (s14A): OPTIONAL SUPPLIED evidence sink, called once with the computed decision BEFORE any block/Gateway effect; an unusable/raising sink refuses
                    from ..health.carried_evidence import record_decision; record_decision(carried_evidence_sink, "FW", consumer_manifest_id, entry, use, _imp)
                if use == "BLOCK_PROVEN_DEPENDENCY" or use.startswith("REFUSE_"): raise G.HealthImpactBlocked(use, _imp)      # O-9: a Refusal with the same code; the Gateway judges it at T on the settlement route
            return self._core.gateway_health(fk.key(), fk.feature_version, now, ref, resolved_at, binding=binding, require_ancestry=True)
        if parent_settlement is not None: parent_settlement.admit(request_id, identity, instrument_id, timeframe_id, step_index, event_time)      # R112 (opt-in, SIM): the declared parent children are admitted/resolved through the SAME Gateway BEFORE the principal window (None = the former call exactly)
        d = self.gateway.resolve_window(request_id, identity, entry, instrument_id, timeframe_id, step_index, event_time, G.HealthSupplier(_dependency_work), request_basis=request_basis, data_vintage_mode=data_vintage_mode, intent=intent, **({} if consumer_h1 is None else {"consumer_h1": consumer_h1}))      # R87: optional H1 forwarding (omitted => the call is byte-for-byte the former one); STEP 1 G4: the exact request basis (mode, source/vintage basis, causal policy) and any second mode representation travel to the Gateway decision; the admitted manifest's own requirement is read there
        if parent_settlement is not None: parent_settlement.settle(request_id, identity, d, instrument_id, timeframe_id, step_index, event_time)      # R112 (opt-in, SIM): the parent response is ISSUED, recovered by a fresh issuer and read back BEFORE the receiver; a refusal here is raised before any receiver effect
        from ..fw import receiver as FWR      # R95: FW-only receiver, imported only on the actual FW delivery branch (the ML-only path never reaches it)
        got = FWR.receive_verified(d, entry, instrument_id, timeframe_id, tables, self.gateway)
        if snapshot is not None:                                             # R53: the FW receiver refuses a delivered ROW the Core's resolved per-timeframe composition contradicts (the Gateway's final outcome stays immutable)
            from .row_snapshot import row_snapshot_blockers
            bl = row_snapshot_blockers(snapshot, d.entry) if hasattr(d, "entry") else ("ROW_SNAPSHOT_NO_DELIVERED_ENTRY",)
            if bl: raise Refusal(",".join(bl), code="NON_DELIVERY")
        return got
    def deliver_ml(self, request_id, identity, entry, instrument_id, timeframe_id, step_index, event_time, result: CompositionResult, *, binding, now, ref, resolved_at, tables, row_id, generation_ref, vintage_mode, omissions, exclusion_reason, health=None, consumer_manifest_id=None, carried_evidence_sink=None, request_basis=None, intent=None, consumer_h1=None, parent_settlement=None):
        """R53: the ML twin of `deliver`: the SAME composed Core Health (require_ancestry=True), the SAME Gateway window path (ML's OWN consumer-local outcome under the durable final store) and then `ml.receiver.build_row`. A required non-delivery needs the caller's explicit tagged exclusion reason (build_row refuses without); the returned row is `included` only for a delivered Binding. The ML closure check (optional `health`) uses the ML consumer kind. Nothing here fabricates a generation, dataset or manifest: `generation_ref`/`vintage_mode`/`omissions` are supplied."""
        if self.gateway is None or result.feature_key is None: raise Refusal("not published", code="COMPOSITION_NOT_PUBLISHED")
        fk = self._owning_subject(result, entry, binding); self._use_sync(fk)                   # R57 amendment 13: durable comparison at USE (R56: same ordering as `deliver`
        if carried_evidence_sink is not None and not self._core.subject_associated(fk.key(), binding): raise Refusal(fk.key(), code="COMPOSITION_SUBJECT_ASSOCIATION_UNBOUND")      # R56 (opted-in only): the Core's EXISTING caller-asserted subject association must hold BEFORE any supplier/sink effect; legacy callers are unchanged (gateway_health still holds an unassociated binding)
        if carried_evidence_sink is not None and health is None: raise Refusal("no carried decision to record", code="CARRIED_EVIDENCE_REQUIRES_HEALTH_SUPPLIER_HELD")
        def _dependency_work():                                              # BATCH 103 item 3: same as `deliver`: impact/carried-evidence/Core Health work runs only when the Gateway evaluates a timely window
            if health is not None:
                use, _imp = health.decide(consumer_manifest_id, "ML", entry)
                if carried_evidence_sink is not None:                            # R56 (s14A): OPTIONAL SUPPLIED evidence sink, called once with the computed decision BEFORE any block/Gateway effect; an unusable/raising sink refuses
                    from ..health.carried_evidence import record_decision; record_decision(carried_evidence_sink, "ML", consumer_manifest_id, entry, use, _imp)
                if use == "BLOCK_PROVEN_DEPENDENCY" or use.startswith("REFUSE_"): raise G.HealthImpactBlocked(use, _imp)      # O-9: a Refusal with the same code; the Gateway judges it at T on the settlement route
            return self._core.gateway_health(fk.key(), fk.feature_version, now, ref, resolved_at, binding=binding, require_ancestry=True)
        if parent_settlement is not None: parent_settlement.admit(request_id, identity, instrument_id, timeframe_id, step_index, event_time)      # R112 (opt-in, SIM): as in `deliver`
        d = self.gateway.resolve_window(request_id, identity, entry, instrument_id, timeframe_id, step_index, event_time, G.HealthSupplier(_dependency_work), request_basis=request_basis, second_mode=vintage_mode, intent=intent, **({} if consumer_h1 is None else {"consumer_h1": consumer_h1}))      # STEP 1 G4 (review MEDIUM-2): the ML view's requested mode is a SECOND representation that must agree with any request basis; with no basis the legacy route (and its pin) is unchanged
        if parent_settlement is not None: parent_settlement.settle(request_id, identity, d, instrument_id, timeframe_id, step_index, event_time)      # R112 (opt-in, SIM): as in `deliver`, before build_row
        return MLR.build_row(row_id, generation_ref, [entry], [d], self.gateway, vintage_mode, omissions, exclusion_reason, tables=tables)
