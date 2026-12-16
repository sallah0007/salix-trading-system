"""The whole Tracker lifecycle, in the frozen order:
SAFE INTAKE -> ADMISSIBILITY -> FEATURE IDENTIFICATION -> CLASSIFICATION -> CERTIFICATION -> MATERIALIZATION ->
RECORDING VERIFICATION, then CANONICAL ACCEPTANCE (status transition). PUBLISHABLE is a later explicit call.

Authority: orders/claims are journal-verified (tracker_component.ClaimService). The acceptance step first EXERCISES
the claim (CLAIM_CONSUMED, compare-and-append on the claims journal re-verifying order validity at the commit
point) and then appends CANONICAL_ACCEPTED carrying that consumption record as its witness. A crash between the two
leaves a consumed claim with no acceptance; a retry of the same request completes it (idempotent)."""
from ..storage.authority_class import QUALIFIED, SIMULATION, authority_class_of
from ..storage.keys import accepted_materialization_key
from ..storage.byte_primitives import canonical_bytes
from dataclasses import dataclass, field
from typing import Optional, Any
from tracker_component.canonical import canonical_json
from tracker_component.journal_port import HeadMismatch
from tracker_component.claims import Refusal as ClaimRefusal
from tracker_component import report as R
from tracker_identity import safe_intake_built_identity, identity_lookup
from ..errors import Refusal, StaleFence, UnknownCommit, IntegrityFailure
from ..coordination import transition_record as T
from ..coordination.recovery import resolve_unknown_commit, COMMITTED
from ..replay import replay
from ..coordination import attempt_time as AT
from ..authority import AuthorityRef
from .terminal_identity import subject_terminal_resolution, UNRESOLVED
from .quant_intake_adapter import (admit, reserve_authority, build_safe_intake_report, build_candidate,
                                   QUANT_FEATURE, NO_QUANT_FEATURE, CLASSIFICATION_UNRESOLVED, FAILED_REQUESTED_BUILD, BuildPackage, DutyEvidence, unresolved_mandatory)
from ..composer.expression.canonical_encoding import encode_manifest
from .quant_certification import certify
from ..composer.expression.hashing import manifest_hash
from .materialization.stateful_materializer import StatefulMaterializer
from .verification.stateful_verifier import verify_materialization, probe_for, record_shape_problems
import json
from .verification.verification_result import SCOPE_MATERIALIZATION

@dataclass
class BaselineBinding:
    store: Any
    era_boundary: Any
    search_policy: Any
    normalizer: Any

@dataclass
class Outcome:
    stage: str
    classification: str
    report: Optional[dict] = None
    admission: Any = None
    certification: Any = None
    materialization: Optional[dict] = None
    verification: Any = None
    accepted: Any = None           # JournalRecord of CANONICAL_ACCEPTED
    authority_ref: Optional[str] = None
    failures: list = field(default_factory=list)
    duty_evidence: Optional[object] = None
    simulation: bool = False
    typed_certification: Any = None       # R56 optional supplied typed certification result (None = legacy route: NOT typed-certified)
    provenance_evidence_digest: Optional[str] = None      # R56 B17: digest of the ORIGINAL stored run-provenance evidence (None = legacy/not opted in); an anchor outside the evidence store may hold it
    upstream_basis_digest: Optional[str] = None      # R56 BATCH 46: digest of the ORIGINAL stored checked upstream basis record (None = legacy/not opted in); an ANCHOR OUTSIDE the store may hold it (B17 convention): the stored record's own check is self-consistency only
    classification_source_ref: Optional[str] = None      # TR-06/D8: set only when a SUPPLIED verified request-classification source confirmed NO_QUANT_FEATURE for exactly this order/request (never set on the caller-flag route)
    terminal_identities: tuple = ()      # typed, subject-bound TerminalIdentity results (report-only); NOT in the intake report: CANONICAL_SURVIVOR stays None

    @property
    def limits(self):
        """Duties the Tracker could not determine for this outcome (class-to-structure capability compatibility; full s28 conformance). Acceptance does not certify them."""
        done = self.duty_evidence.duties if (self.simulation and isinstance(self.duty_evidence, DutyEvidence)) else frozenset()
        extra = (("SIMULATION_NOT_QUALIFIED", "DUTY_EVIDENCE_IS_SIMULATED:" + self.duty_evidence.evidence_ref),) if (self.simulation and self.accepted is not None) else ()
        if self.terminal_identities:
            extra += (("CANONICAL_SURVIVOR_REPORT_SLOT", "UNBOUND_NO_ACCEPTED_REPORT_ENCODING_FOR_TERMINAL_IDENTITY_NOT_CONNECTED_TO_REPORT"),)
        if self.classification == NO_QUANT_FEATURE and self.classification_source_ref is not None:
            extra += (("NO_QUANT_CLASSIFICATION", "SUPPLIED_CLASSIFICATION_SOURCE_NOT_QUALIFIED:" + self.classification_source_ref),)
        elif self.classification == NO_QUANT_FEATURE:
            extra += (("NO_QUANT_CLASSIFICATION", "CALLER_FLAG_NOT_SOURCE_VERIFIED_NO_SOURCE_OWNED_MAPPING"),)
        return tuple(u for u in getattr(self.admission, "unverified", ()) if u[0] not in done) + extra

    @property
    def typed_certification_label(self):
        """Separate from `limits` (its contents are a pinned contract). Legacy SIM route (no port) is explicitly NOT typed-certified; a supplied PASS is function-identity over SUPPLIED inputs only."""
        t = self.typed_certification
        if t is None: return "NOT_SUPPLIED_LEGACY_SIM_ROUTE_NOT_TYPED_CERTIFIED"
        return "SUPPLIED_%s_FUNCTION_IDENTITY_ONLY_NOT_QUALIFIED" % getattr(t, "status", "UNKNOWN")
    @property
    def accepted_ok(self):
        return self.accepted is not None

PERMANENT_ORDER_REFUSALS = frozenset(("ORDER_REVOKED", "ORDER_REVOKED_BY_GRANT", "ORDER_EXPIRED", "ISSUER_NOT_ANCHORED", "SOURCE_BINDING_MISMATCH"))          # Root255: outcomes of ClaimService._verify_order that no later read of the same order can undo
class TrackerPipeline:
    def __init__(self, *, store, claims, journals, clock, events, accepted_fit_generations=None, baseline=None, conformance_source=None, duty_source=None, simulation=False, producer_authority=None, ancestry_resolver=None, attempt_time_port=None, input_resolver=None, typed_certification=None, fitting_source=None, provenance_source=None, independence_source=None, permitted_contract_source=None, upstream_metadata_source=None, classification_source=None):
        self._store, self._claims, self._journals = store, claims, journals
        self._clock, self._events = clock, events; self._rec_snap = {}; self.sink_failures = 0          # R37: telemetry is NON-authoritative; a failing sink is counted and never changes, masks or aborts a pipeline outcome
        self._fits = dict(accepted_fit_generations or {})
        self._baseline = baseline
        self._conformance_source = conformance_source
        if typed_certification is not None and not callable(typed_certification): raise Refusal("typed_certification", code="PIPELINE_TYPED_CERTIFICATION_PORT_INVALID")
        self._typed_cert = typed_certification          # OPTIONAL SUPPLIED typed certification (`typed_certification.typed_certification_port`); absent = legacy SIM route, explicitly NOT typed-certified (limits), never a global denial
        if attempt_time_port is not None: AT.port_ok(attempt_time_port)          # R52 E03-F1: SUPPLIED candidate acceptance-time port (None => no time field is written; historical/untimed records stay UNKNOWN). A plain supplied port is NOT an admitted clock: nothing here qualifies.
        self._attempt_time_port = attempt_time_port
        if provenance_source is not None and not callable(provenance_source): raise Refusal("provenance_source", code="PIPELINE_PROVENANCE_PORT_INVALID")
        if independence_source is not None and (not callable(independence_source) or provenance_source is None): raise Refusal("independence_source", code="PIPELINE_INDEPENDENCE_PORT_INVALID")
        self._independence_source = independence_source        # R56 B17 OPTIONAL SUPPLIED source-defined independence relation readback (UFV4 p70/p71); requires provenance_source
        self._provenance_source = provenance_source           # R56 B17 OPTIONAL SUPPLIED actual-run composer/evaluator provenance readback; None => legacy, unchanged
        if classification_source is not None and not callable(classification_source): raise Refusal("classification_source", code="PIPELINE_CLASSIFICATION_SOURCE_PORT_INVALID")
        self._classification_source = classification_source   # OPTIONAL SUPPLIED verified request-classification readback (TR-06/D8): returns a VerifiedRequestClassification bound to exactly this order/request, or None. Absent => the qualified NO_QUANT route stays HELD (unchanged). A supplied source is NOT a qualified provider: the outcome says so in `limits`.
        self._permitted_source = permitted_contract_source   # R56 B07 OPTIONAL SUPPLIED ordered-contract readback (None => PERMITTED stays HELD)
        self._upstream_metadata_source = upstream_metadata_source      # R56 BATCH 41 OPTIONAL SUPPLIED upstream-metadata readback (MLCore p998), forwarded to the SAME admit; None => legacy unchanged
        self._fitting_source = fitting_source                # R56 OPTIONAL SUPPLIED fitting-manifest readback (Registry p132 seven duties); None => legacy, unchanged
        self._input_resolver = input_resolver                # R55: SUPPLIED resolver for s28 'every input must resolve' (None => duty stays unverified, named)
        self._ancestry_resolver = ancestry_resolver          # R54: EXPLICIT owner-supplied ancestry resolver (None => learned-derived builds are held as ancestry UNKNOWN)
        self._producer_authority = producer_authority        # SUPPLIED source-owned seven-field authority (None => the duty is labelled unverified, not invented)
        # AUTHORITY-CLASS BOUNDARY: the caller's simulation flag cannot choose where records land. Simulation needs a SIMULATION store/journals/claims; a qualified run needs QUALIFIED ones,
        # so a simulated acceptance can never be written into an ordinary namespace and the distinction survives restart/replay/rebuild/publication (it is a property of the store).
        want = SIMULATION if simulation else QUALIFIED
        for nm, obj in (("store", store), ("journals", journals), ("claims", claims)):
            if authority_class_of(obj) != want:
                raise Refusal("%s is %s but pipeline simulation=%s" % (nm, authority_class_of(obj), bool(simulation)), code="AUTHORITY_CLASS_MISMATCH")
        self._simulation = bool(simulation)                  # explicit SIMULATION only: DutyEvidence may stand in and the baseline may be absent; such outcomes are never qualified
        self._duty_source = duty_source                      # Tracker-originated DutyEvidence provider; None (the only real state today) holds every mandatory duty
        self._mat = StatefulMaterializer(store)

    # ------------------------------------------------------------------ helpers
    def _reject(self, pkg, adm, stage, claim_id=None, extra=None):
        for item in (extra or []):
            adm.failed.append(item)
        adm.classification = FAILED_REQUESTED_BUILD
        if claim_id:
            try:
                self._claims.release(claim_id, "INTAKE_FAILED:" + stage)
            except ClaimRefusal:
                pass
        dup = any(d == "DUPLICATE" for d, _ in adm.failed)
        near = getattr(pkg.lookup_outcome, "value", pkg.lookup_outcome) == "NEAR_MATCH"
        if dup and len(adm.failed) == 1:
            verdict, decision = ("REVIEW_REQUIRED", "REVIEW_REQUIRED") if near else ("REUSE_EXISTING", "REUSE_EXISTING_CANONICAL_FEATURE")
        else:
            verdict, decision = "REJECT_FAIL_CLOSED", "REJECTED_INVALID"
        report = build_safe_intake_report(pkg, adm, clock=self._clock, verdict=verdict, identity_decision=decision,
                                          registry_ref=None)
        self._emit("INTAKE_REJECTED", stage=stage, attempt=pkg.attempt_id, failed=list(adm.failed))
        return Outcome(stage, FAILED_REQUESTED_BUILD, report=report, admission=adm, failures=list(adm.failed))

    def _release(self, claim_id, why):
        try:
            self._claims.release(claim_id, why)
        except ClaimRefusal:
            pass

    # -------------------------------------------------------------------- run
    def _order_access_of(self, order_id):
        """R56 B07: the ONE order authority's own stored OUTCOME_INFORMATION_ACCESS constraint (ClaimService.verified_order); a missing order/claim authority or an unverifiable order RAISES (HELD in the caller), never defaults."""
        c = self._claims.verified_order(order_id).constraints
        return None if c is None else c.get("OUTCOME_INFORMATION_ACCESS")
    def _order_contract_reader(self, pkg):
        """R56 Root249: the existing opt-in order-local-contract readback wired through the owning pipeline: the verified order's stored constraints (ClaimService.verified_order, the ONE order authority) are compared with the package's request_record at the SAME admit, before claim/certification/materialization. Root253 COMPLETENESS: the DISTINGUISHING BASIS is the stored order itself. An order whose stored constraints declare a consumer-local contract obliges the record to carry it, so a record with NO local field against such an order is refused (ORDER_LOCAL_CONTRACT_OMITS:*) like any partial omission. LEGACY: an order that is readable with constraints None / no local-family field (e.g. Rig.issue ConstructionOrder) is unchanged; an unverifiable order is left to the established CONSTRUCTION_AUTHORITY refusal in reserve_authority (no claim) (the exception propagates to admit's ORDER_LOCAL_CONTRACT_READBACK_HELD). The value grammar of ALLOWED_INPUTS and its relation to manifest inputs stay HELD (opaque canonical-bytes comparison only)."""
        from ..composer.order_authority import local_family
        rr = pkg.request_record
        has_local = isinstance(rr, dict) and any(type(k) is str and local_family(k) for k in rr)
        claims = self._claims; state = {"no_order": False}
        def read(order_id):
            mirror = {k: v for k, v in rr.items() if type(k) is str and local_family(k)} if isinstance(rr, dict) else {}          # "nothing to compare": the record's own local values
            try: c = claims.verified_order(order_id).constraints          # the ONE order authority
            except ClaimRefusal as e:
                code = getattr(e, "code", None) or (e.args[0] if e.args else None)
                if code in PERMANENT_ORDER_REFUSALS: return mirror          # permanent facts about the order (revoked / expired / issuer or source binding not anchored): reserve_authority necessarily refuses the same way, and keeps the established CONSTRUCTION_AUTHORITY reason
                if code == "NO_ORDER": state["no_order"] = True; return mirror          # not permanent: run() refuses directly from THIS basis with the established CONSTRUCTION_AUTHORITY:NO_ORDER before duty/reserve
                raise                                         # any other typed refusal (e.g. FENCE_RACE_EXHAUSTED: basis never stabilised) => admit HELD
            # any non-ClaimRefusal exception (journal/store failure) propagates => admit ORDER_LOCAL_CONTRACT_READBACK_HELD, before duty/claim/materialization
            if c is None: return mirror              # a Rig.issue-style ConstructionOrder with constraints=None declares NO contract: genuine legacy, unchanged
            return c
        read.state = state
        return read
    def _admission_of(self, pkg):
        """The ONE admission read used by `run` and by a caller that must judge a package WITHOUT running it (Composition's supplied-outcome path): the existing `admit` over this pipeline's own sources and the order-local readback. Reads only; returns (admission, order-contract reader)."""
        _rd = self._order_contract_reader(pkg)
        adm = admit(pkg, accepted_fit_generations=self._fits, conformance=None if self._conformance_source is None else self._conformance_source(pkg), producer_authority=self._producer_authority, ancestry_resolver=getattr(self, "_ancestry_resolver", None), input_resolver=getattr(self, "_input_resolver", None), fitting_source=getattr(self, "_fitting_source", None), upstream_metadata_source=getattr(self, "_upstream_metadata_source", None), order_access_of=(None if (getattr(self, "_fitting_source", None) is None and getattr(self, "_permitted_source", None) is None) else self._order_access_of), permitted_contract_source=getattr(self, "_permitted_source", None), order_contract_of=_rd, order_pin_policy=getattr(self, "_order_pin_policy", None))
        return adm, _rd
    def admission_defect(self, pkg):
        """R57 amendment 3 item 1: a read-only verdict on whether THIS package, on its own, passes the existing admission rules `run` applies before any effect: a quant classification, no admission failure, the verified order present, and no unresolved mandatory verification (held cases stay held). Returns (None, admission) or (code, admission). Nothing is reserved, certified, materialized, accepted or written."""
        adm, rd = self._admission_of(pkg)
        if adm.classification == NO_QUANT_FEATURE: return "PACKAGE_IS_NOT_A_QUANT_BUILD", adm
        if not adm.admissible: return "PACKAGE_NOT_ADMISSIBLE:" + ",".join("%s=%s" % (a, b) for a, b in adm.failed[:3]), adm
        if rd.state["no_order"]: return "PACKAGE_ORDER_NOT_VERIFIED:NO_ORDER", adm
        duty_ev = None if self._duty_source is None else self._duty_source(pkg, adm)
        held = unresolved_mandatory(adm, duty_ev, simulation=self._simulation, baseline_connected=self._baseline is not None)
        if held: return "PACKAGE_MANDATORY_VERIFICATION_HELD:" + ",".join(str(h) for h in held[:3]), adm
        return None, adm

    @staticmethod
    def _lineage_malformed(lineage):
        """A lineage read is a list/tuple of reason strings (empty = none). Anything else is NOT an empty answer: unreadable, never absence."""
        return type(lineage) not in (list, tuple) or not all(type(reason) is str for reason in lineage)
    def _no_quant_lineage_conflict(self, pkg, adm, lineage):
        if lineage:
            return self._reject(pkg, adm, "CLASSIFICATION", None, [
                ("CLASSIFICATION", "NO_QUANT_FLAG_CONTRADICTS_GOVERNED_LINEAGE:" + ",".join(lineage))
            ])
        return None

    def use_order_pin_policy(self, label):
        """R82: OPT-IN explicit versioned strict applicability for fields the order pinned (e.g. `SIM_STRICT_PINS_V1`). Default (never called) is the R81 contradiction-only behaviour; an unknown label is HELD at admission."""
        self._order_pin_policy = label
    def run(self, pkg: BuildPackage) -> Outcome:
        self._rec_snap.pop((pkg.request_id, pkg.attempt_id), None)      # R103: a snapshot never carries over from an earlier run with the same ids
        self._emit("INTAKE_STARTED", attempt=pkg.attempt_id, request=pkg.request_id)
        adm, _rd = self._admission_of(pkg)
        if adm.classification == NO_QUANT_FEATURE:
            lineage = self._claims.lineage(pkg.order_id, pkg.request_id)
            if self._lineage_malformed(lineage):          # TR-06 review: the FIRST read is held on the same terms as the recheck (a malformed answer is not an empty one)
                self._emit("CLASSIFICATION_UNRESOLVED_HELD", attempt=pkg.attempt_id)
                return Outcome("CLASSIFICATION", CLASSIFICATION_UNRESOLVED, admission=adm, failures=[("CLASSIFICATION", "CLASSIFICATION_LINEAGE_READ_MALFORMED")])
            conflict = self._no_quant_lineage_conflict(pkg, adm, lineage)
            if conflict is not None:
                return conflict
            if not self._simulation and self._classification_source is not None:
                from .request_classification_source import verify_supplied_classification
                ok, ref, why = verify_supplied_classification(self._classification_source, pkg, NO_QUANT_FEATURE)
                if ok:
                    # TR-06/D8. The supplied read can overlap issuance, revocation or a
                    # request claim. Recheck the relevant lineage before reporting success.
                    try:
                        lineage = self._claims.lineage(pkg.order_id, pkg.request_id)
                    except Exception:
                        lineage = None
                    if self._lineage_malformed(lineage):
                        self._emit("CLASSIFICATION_UNRESOLVED_HELD", attempt=pkg.attempt_id)
                        return Outcome("CLASSIFICATION", CLASSIFICATION_UNRESOLVED, admission=adm,
                                       failures=[("CLASSIFICATION", "CLASSIFICATION_LINEAGE_RECHECK_UNAVAILABLE")])
                    conflict = self._no_quant_lineage_conflict(pkg, adm, lineage)
                    if conflict is not None:
                        return conflict
                    self._emit("NO_QUANT_FEATURE", attempt=pkg.attempt_id)
                    return Outcome("CLASSIFICATION", NO_QUANT_FEATURE, admission=adm, simulation=False, classification_source_ref=ref)
                self._emit("CLASSIFICATION_UNRESOLVED_HELD", attempt=pkg.attempt_id)
                return Outcome("CLASSIFICATION", CLASSIFICATION_UNRESOLVED, admission=adm, failures=[("CLASSIFICATION", why)])
            if not self._simulation:
                # QUALIFIED route: the three-way DIRECT_TRACKER / COMPOSER_BUILT_QUANT / NO_QUANT router sits at Tracker<->Composer (Build Plan para 1256) and its source-owned mapping from the governed
                # request to a classification is NOT bound here. An empty ClaimService.lineage() is absence in THIS journal, not proof that the governed request asked for no feature (unknown or
                # unbound order/request ids give the same empty answer). Unknown source identity is therefore HELD/UNRESOLVED, never interpreted as NO_QUANT_FEATURE. A genuine no-quant positive
                # exists only in explicit simulation until a verified Tracker classification source is supplied by its owner.
                self._emit("CLASSIFICATION_UNRESOLVED_HELD", attempt=pkg.attempt_id)
                return Outcome("CLASSIFICATION", CLASSIFICATION_UNRESOLVED, admission=adm,
                               failures=[("CLASSIFICATION", "NO_QUANT_NOT_VERIFIED_NO_SOURCE_OWNED_REQUEST_CLASSIFICATION_MAPPING")])
            self._emit("NO_QUANT_FEATURE", attempt=pkg.attempt_id)
            return Outcome("CLASSIFICATION", NO_QUANT_FEATURE, admission=adm, simulation=self._simulation)
        if not adm.admissible:
            return self._reject(pkg, adm, "ADMISSIBILITY")
        if _rd.state["no_order"]:                            # Root257: the ORIGINAL basis read NO_ORDER: keep the established reason directly, BEFORE duty, reserve (no CLAIM_BOUND/CLAIM_RELEASED) and materialization; a later caller obtains a new verified, compared basis through this same entry point
            adm.failed.append(("CONSTRUCTION_AUTHORITY", "NO_ORDER")); adm.classification = FAILED_REQUESTED_BUILD
            return self._reject(pkg, adm, "ADMISSIBILITY")
        duty_ev = None if self._duty_source is None else self._duty_source(pkg, adm)
        held = unresolved_mandatory(adm, duty_ev, simulation=self._simulation, baseline_connected=self._baseline is not None)
        if held:                                              # Parent capability-class/structure firewall + governed-before-build binding: held BEFORE claim, certify, materialize, accept
            o = self._reject(pkg, adm, "MANDATORY_VERIFICATION_HELD", None, held)
            o.duty_evidence = duty_ev if isinstance(duty_ev, DutyEvidence) else None
            return o
        claim = reserve_authority(self._claims, pkg, adm)
        if claim is None:
            return self._reject(pkg, adm, "ADMISSIBILITY")
        claim_id = claim["claim_id"]
        if claim.get("state") not in ("BOUND", "CONSUMED"):
            # R57: claims.reserve is idempotent per request id and returns the existing row even when it was RELEASED/ABANDONED. A request whose claim is no longer active is refused BEFORE certification, materialization, baseline lookup (a mutation) or acceptance;
            # BOUND (live) and CONSUMED (exact replay / crash recovery, decided by _accept's exact-replay guard) proceed unchanged. Nothing is released, rebound or relabelled here.
            return self._reject(pkg, adm, "CLAIM_NOT_ACTIVE", None, [("CONSTRUCTION_AUTHORITY", "CLAIM_NOT_BOUND:" + str(claim.get("state")))])
        fk, manifest = adm.feature_key, adm.manifest

        probe = probe_for(encode_manifest(manifest))      # verifier-authored probe, derived from the stored bytes
        cert = certify(manifest, probe)
        if cert.status != "CERTIFIED":
            o = self._reject(pkg, adm, "CERTIFICATION", claim_id, [("CERTIFICATION", r) for r in cert.reasons])
            o.certification = cert
            return o
        tc = None
        if self._typed_cert is not None:                       # s27 CERTIFICATION on the SAME exact typed manifest, BEFORE materialization; HELD or FAIL refuses here
            from .typed_certification import TypedCertification
            from .verification.independent_typed_receipt import matches_typed_pass
            expression = manifest_hash(manifest)
            try:
                tc = self._typed_cert(expression)
            except Exception:
                tc = None
                tcode = "TYPED_CERTIFICATION_PORT_RAISED"
            else:
                tcode = None
                if type(tc) is not TypedCertification or type(tc.status) is not str:
                    tc, tcode = None, "TYPED_CERTIFICATION_INVALID_RESULT"
                elif tc.status == "PASS" and not matches_typed_pass(tc, expression, tc.typed_manifest_hash):
                    tc, tcode = None, "TYPED_CERTIFICATION_RECEIPT_MISMATCH"
            if tcode is not None or tc.status != "PASS":
                try:
                    reasons = [tcode] if tcode else tc.reasons or ["RESULT_NOT_PASS"]
                except Exception:
                    reasons = ["TYPED_CERTIFICATION_INVALID_RESULT"]
                o = self._reject(pkg, adm, "CERTIFICATION", claim_id, [("TYPED_CERTIFICATION", r) for r in reasons])
                o.certification, o.typed_certification = cert, tc
                return o

        try:
            rec = self._mat.materialize(manifest, probe)
        except (Refusal, IntegrityFailure) as e:
            return self._reject(pkg, adm, "MATERIALIZATION", claim_id, [("MATERIALIZATION", e.code)])

        _sp = record_shape_problems(rec)      # R103: validate BEFORE any formatting/hashing/lookup and own a DETACHED snapshot of the exact bytes the checks see; the producer's retained dict is never used again
        if _sp:
            return self._reject(pkg, adm, "MATERIALIZATION", claim_id, [("MATERIALIZATION", "MATERIALIZATION_RECORD_MALFORMED:" + _sp[0])])
        try: _snap = canonical_bytes(rec); rec = json.loads(_snap.decode("utf-8"))
        except Exception: return self._reject(pkg, adm, "MATERIALIZATION", claim_id, [("MATERIALIZATION", "MATERIALIZATION_RECORD_NOT_CANONICAL_HELD")])
        self._rec_snap[(pkg.request_id, pkg.attempt_id)] = _snap
        ver = verify_materialization(
            store_get=lambda k: (lambda g: None if g is None else g[0])(self._store.get(k)), record=rec,
            declared={"manifest_hash": pkg.declared_manifest_hash, "graph_hash": pkg.declared_graph_hash,
                      "program_hash": pkg.declared_program_hash},
            expect_scope_key=fk.key())
        if ver.status != "PASS":
            o = self._reject(pkg, adm, "RECORDING_VERIFICATION", claim_id,
                             [("INDEPENDENT_VERIFICATION", r) for r in ver.reasons])
            o.certification, o.materialization, o.verification = cert, rec, ver
            return o

        provenance_digest = None; upstream_digest = None
        if self._provenance_source is not None:                # R56 B17 (opted in only): the supplied record must relate to THIS run; missing = HELD, foreign/malformed/raising = refused BEFORE baseline registration and acceptance
            from .run_provenance import check_run_provenance, subject_of, store_evidence, evidence_digest
            pf, pev = check_run_provenance(subject_of(pkg, rec, ver), self._provenance_source, self._independence_source)
            if not pf:
                try: store_evidence(self._store, pev); provenance_digest = evidence_digest(pev)         # the checked record is persisted (existing ObjectStore) BEFORE acceptance; a different stored record under the same verification is refused
                except Refusal as e: pf = [e.code]
                except Exception: pf = ["RUN_PROVENANCE_PERSIST_FAILED"]
            if pf:
                o = self._reject(pkg, adm, "RUN_PROVENANCE", claim_id, [("RUN_PROVENANCE", c) for c in pf])
                o.certification, o.materialization, o.verification = cert, rec, ver
                return o
        if self._upstream_metadata_source is not None and getattr(adm, "upstream_basis", None) is not None:      # R56 BATCH 45 (opted in only): the CHECKED original basis is persisted (existing ObjectStore) BEFORE acceptance; a failed persist refuses before acceptance
            from . import upstream_basis as UB
            try: ub_rec = UB.record_of(pkg, rec, ver, adm.upstream_basis); UB.store_basis(self._store, ub_rec); upstream_digest = UB.digest_of(ub_rec)
            except Refusal as e:
                o = self._reject(pkg, adm, "UPSTREAM_BASIS", claim_id, [("UPSTREAM_BASIS", e.code)])
                o.certification, o.materialization, o.verification = cert, rec, ver
                return o
        if self._baseline is not None:
            if claim.get("state") == "BOUND" and self._claims.authorizes(adm.subject_key, pkg.request_id) is not True:
                # R57 item 2: the baseline step ISSUES a structural claim (a mutation) that this pipeline never releases. The claim was BOUND when read at the top of run(); if it was released, expired, revoked or its order closed during the
                # (possibly long) certification/materialization/verification, the fresh authority check fails here and NOTHING is issued. This is a pre-mutation guard, NOT atomic fencing: a release between this read and identity_lookup is still possible
                # because the component claims journal and the baseline store share no compare-and-claim primitive. That residual window is HELD, not closed (no re-read atomicity is claimed, no auto-release, no overwrite).
                o = self._reject(pkg, adm, "CLAIM_NOT_ACTIVE", claim_id, [("CONSTRUCTION_AUTHORITY", "AUTHORITY_LOST_BEFORE_BASELINE")])
                o.certification, o.materialization, o.verification = cert, rec, ver
                return o
            problems, terminals = self._register_baseline(pkg, adm, ver)
            if problems:
                o = self._reject(pkg, adm, "BASELINE_REGISTRATION", claim_id, [("BASELINE_REGISTRATION", p) for p in problems])
                o.certification, o.materialization, o.verification = cert, rec, ver
                o.terminal_identities = terminals
                return o

        report = build_safe_intake_report(pkg, adm, clock=self._clock, verdict="ACCEPT_FOR_REGISTRY",
                                          identity_decision="NEW_CANONICAL_FEATURE", registry_ref="PROPOSED:" + fk.key())
        try:
            accepted = self._accept(pkg, adm, cert, rec, ver, report)
        except ClaimRefusal as e:
            # authority was withdrawn/expired before it could be exercised: nothing was accepted
            self._emit("ACCEPTANCE_REFUSED", code=e.code, attempt=pkg.attempt_id)
            self._release(claim_id, "AUTHORITY_REFUSED:" + e.code)
            raise Refusal(str(e), code=e.code)
        except (Refusal, StaleFence) as e:
            code = getattr(e, "code", "ACCEPTANCE_REFUSED")
            self._emit("ACCEPTANCE_REFUSED", code=code, attempt=pkg.attempt_id)
            if code in ("VERSION_CONFLICT", "ILLEGAL_TRANSITION", "ACCEPTED_BY_OTHER_OPERATION"):          # an UNSPENT BOUND claim is released as before; a spent (CONSUMED) loser is never released or relabelled (the claim ledger refuses it)
                self._release(claim_id, "ACCEPTANCE_REFUSED:" + code)
            raise
        ref = AuthorityRef(fk.namespace(), accepted.seq, accepted.record_hash).to_str()
        self._emit("CANONICAL_ACCEPTED", attempt=pkg.attempt_id, authority=ref)
        return Outcome("CANONICAL_ACCEPTANCE", QUANT_FEATURE, report=report, admission=adm, certification=cert,
                       materialization=rec, verification=ver, accepted=accepted, authority_ref=ref, duty_evidence=duty_ev, simulation=self._simulation, typed_certification=tc, upstream_basis_digest=upstream_digest, provenance_evidence_digest=provenance_digest)

    def _require_exact_replay(self, pkg, adm, cert, rec, ver, report, fk, claim_id, body):
        """Raise unless the already accepted record is exactly this operation's own acceptance: same claim (consumed, same request/order/subject), same consumption witness, same attempt, same feature key,
        and the same recorded result (graph/program/verification/certification/materialization/report hashes). A missing or malformed witness holds. Reads only; writes nothing."""
        def other(why): raise Refusal("%s already accepted by another operation (%s)" % (fk.key(), why), code="ACCEPTED_BY_OTHER_OPERATION")
        c = self._claims.claim(claim_id)
        if c is None: other("no claim")
        if c.get("state") != "CONSUMED": other("claim state %s" % c.get("state"))
        # order/subject are asserted whenever the caller carries them (TrackerPipeline.run always does). The separated acceptor handler's job payload carries neither, so for that caller the operation identity is
        # request id + attempt id + the claim's own consumption witness + the recorded hashes (a LIMIT, not a relaxation of run()).
        po, ps = getattr(pkg, "order_id", None), getattr(adm, "subject_key", None)
        if c.get("request_id") != pkg.request_id or (po is not None and c.get("order_id") != po) or (ps is not None and c.get("subject_key") != ps): other("claim request/order/subject differ")
        w = self._claims.consumed_record(claim_id)
        if w is None: other("no consumption witness")
        wb = w.body()
        if wb.get("claim_id") != claim_id or wb.get("identity_ref") != fk.key(): other("witness names another claim or feature")
        if body.get("claim_witness") != "claims#%d:%s" % (w.seq, w.record_hash): other("recorded claim witness differs")
        if body.get("attempt_id") != pkg.attempt_id or body.get("feature_key") != fk.key(): other("attempt or feature key differs")
        recorded = (body.get("graph_hash"), body.get("program_hash"), body.get("verification_hash"), body.get("certification_hash"), body.get("materialization_hash"), body.get("safe_intake_report_hash"))
        derived = (rec["graph_hash"], rec["program_hash"], ver.result_hash, cert.cert_hash, rec["materialization_hash"], report["FINAL_REPORT_HASH"])
        if recorded != derived:
            raise Refusal("%s: the recorded acceptance and the newly derived result differ; a new report is never attached to an old authority" % fk.key(), code="REPLAY_EVIDENCE_MISMATCH")

    def _emit(self, kind, **fields):
        try: self._events.emit(kind, **fields)
        except Exception: self.sink_failures += 1

    # ------------------------------------------------------------ baseline step
    def _register_baseline(self, pkg, adm, ver):
        b = self._baseline
        subject = {"subject_mode": "PRE_ID", "feature_id": "", "feature_version": "", "definition_hash": "",
                     "graph_hash": "", "instrument": adm.definition.instrument, "timeframe": adm.definition.timeframe,
                     "lookup_era_scope": "ERA_1_ONLY", "candidate_content": adm.definition.declared_content()}
        lk = identity_lookup(store=b.store, subject=subject, request_id=pkg.request_id, search_policy=b.search_policy, normalizer=b.normalizer)
        if lk.absent_claim_token is None:
            # fail closed exactly as before; the terminal identity AND state of any noncurrent match are REPORTED (never authority: no claim, no resurrection, no substitution)
            tr = subject_terminal_resolution(subject, b.store.all(), b.normalizer, active_era_id=b.store.active_era_id, searched_scopes=tuple(b.search_policy.searched_scopes))
            extra = ["TERMINAL_IDENTITY_UNRESOLVED:" + tr.reason] if tr.status == UNRESOLVED else []
            return (list(lk.errors) or ["BASELINE_LOOKUP_NO_CLAIM"]) + extra, tr.identities
        cand = build_candidate(pkg, adm.definition, claim_request_id=pkg.request_id,
                               creation_evidence_ref="verification:" + ver.result_hash)
        res = safe_intake_built_identity(target_store=b.store, candidate=cand, era_boundary=b.era_boundary,
                                         search_policy=b.search_policy, normalizer=b.normalizer)
        return ([] if res.accepted else list(res.errors)), ()

    # --------------------------------------------------------------- acceptance
    @staticmethod
    def _exact_accepted_record(j, st, basis):
        """The journal's own record for the replayed acceptance, found by position and checked against the replayed state (kind, seq, hash). Anything else is an integrity failure; nothing is synthesised."""
        for r in j.read_from(1):
            if r.seq == st.accepted_seq:
                if r.seq > basis.seq or r.kind != T.CANONICAL_ACCEPTED or r.record_hash != st.accepted_hash:
                    raise IntegrityFailure("replayed acceptance %d does not match the journal record" % st.accepted_seq)
                return r
        raise IntegrityFailure("replayed acceptance %d not found in the journal" % st.accepted_seq)
    def _accept(self, pkg, adm, cert, rec, ver, report):
        fk = adm.feature_key
        ns, version = fk.namespace(), fk.feature_version
        j = self._journals.journal(ns)
        claim_id = "CLAIM:" + pkg.request_id
        seen_times = set()
        _snap = self._rec_snap.get((pkg.request_id, pkg.attempt_id))      # R103: the verified bytes owned since run(); a handoff that no longer matches them is refused BEFORE any claim is spent, and after that point only the owned bytes are used
        if _snap is None: _snap = canonical_bytes(rec)
        elif canonical_bytes(rec) != _snap: raise IntegrityFailure("the materialization record handed to acceptance is not the verified snapshot; refused before any claim is spent")
        rec = json.loads(_snap.decode("utf-8"))
        for _ in range(3):
            if not j.epoch_is_current():          # check the fence BEFORE exercising one-shot authority
                raise StaleFence("fence lost before acceptance")
            basis = j.head()          # R52 (Manager 21:31 acceptance race): ONE HEAD basis is pinned BEFORE the replay/semantic decision, the decision is made only on records through that basis, and the CAS below is against THIS SAME basis (never a refreshed head after port/claim/mint work).
            states = replay(ns, [r for r in j.read_from(1) if r.seq <= basis.seq])
            st = states.get(version)
            if st is not None:
                if st.accepted_body["manifest_hash"] != rec["manifest_hash"]:
                    raise Refusal("%s already accepted with a different manifest" % fk.key(), code="VERSION_CONFLICT")
                # R57: equal manifest alone is NOT an exact replay (two subjects can share a manifest). The existing result is returned ONLY when it is THIS operation's own recorded acceptance;
                # otherwise it is refused (fail closed) and nothing is attached to, spent for, or released from the other operation.
                self._require_exact_replay(pkg, adm, cert, rec, ver, report, fk, claim_id, st.accepted_body)
                _g1 = self._store.get(accepted_materialization_key(rec["materialization_hash"]))          # R57 amendment 5 item 3: a replay is not allowed to hide a retained accepted copy that is NOT the canonical writer's bytes (LF, UTF-16, prefixed duplicate member...): refused as found, nothing rewritten or repaired. ABSENT stays visible as negative evidence downstream.
                if _g1 is not None and _g1[0] != canonical_bytes(rec): raise IntegrityFailure("accepted materialization key holds non-canonical or different bytes at replay; refused as found")
                return self._exact_accepted_record(j, st, basis)       # exact replay of this operation's own acceptance: zero extra spend, zero extra append; returns the REAL verified journal record (never a synthetic view)
            c = self._claims.claim(claim_id)
            if c is None:
                raise Refusal(claim_id, code="NO_CLAIM_AT_ACCEPTANCE")
            _g0 = self._store.get(accepted_materialization_key(rec["materialization_hash"]))
            if _g0 is not None and _g0[0] != canonical_bytes(rec): raise IntegrityFailure("accepted materialization key holds different bytes; refused BEFORE any claim is spent (R57 amendment 4: an observable pre-existing conflict is not discovered after the one-shot spend)")
            if c["state"] == "BOUND":
                self._claims.consume(claim_id, fk.key())
            witness = self._claims.consumed_record(claim_id)
            if witness is None or witness.body().get("identity_ref") != fk.key():
                raise Refusal("claim not consumed for this feature", code="CLAIM_WITNESS_MISSING")
            body = {"feature_key": fk.key(), "feature_version": version, "manifest_hash": rec["manifest_hash"],
                    "graph_hash": rec["graph_hash"], "program_hash": rec["program_hash"], "attempt_id": pkg.attempt_id,
                    "verification_hash": ver.result_hash, "certification_hash": cert.cert_hash,
                    "claim_witness": "claims#%d:%s" % (witness.seq, witness.record_hash),
                    "safe_intake_report_hash": report["FINAL_REPORT_HASH"], "materialization_hash": rec["materialization_hash"]}
            mk = accepted_materialization_key(rec["materialization_hash"]); mb = canonical_bytes(rec)       # the exact verified record is persisted BEFORE the acceptance names it (content-addressed, never overwritten)
            if not self._store.put_if_absent(mk, mb):
                g = self._store.get(mk)
                if g is None or g[0] != mb: raise IntegrityFailure("accepted materialization key %s holds different bytes" % mk)
            if self._attempt_time_port is not None: body[AT.TIME_KEY] = AT.mint_fresh(self._attempt_time_port, seen_times)        # a FRESH time for THIS CAS attempt; a failed CAS rebuilds body/hash/key (loop) and re-mints
            T.validate_body(T.CANONICAL_ACCEPTED, body)
            T.check_transition(None, T.CANONICAL_ACCEPTED)
            head = basis
            if not j.epoch_is_current():
                raise StaleFence("fence lost before acceptance commit")
            try:
                return j.append(head, T.CANONICAL_ACCEPTED, body)
            except HeadMismatch:
                continue
            except UnknownCommit:
                r = AT.find_attempt(j, head, T.CANONICAL_ACCEPTED, canonical_json(body))          # R52: resolve THIS attempt (position + body), not any chain-wide match; landed => the SAME winning record/time, else the loop re-evaluates and re-mints
                if r is not None: return r
                continue
        raise Refusal("head race exhausted", code="FENCE_RACE_EXHAUSTED")

@dataclass(frozen=True)
class _RecordView:
    seq: int
    record_hash: str
