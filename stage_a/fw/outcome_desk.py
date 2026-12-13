"""R37: H1 CONSUMER_BINDING_ID (package field, H3 p288) and MANIFEST_OR_DATASET_BINDING_ID (final-resolution identity field, p54/p250) are DISTINCT fields (Contract 1neiQsQ9AG... H1 p231/p250); they are NEVER compared as if equal. The Gateway entry carries no H1 CONSUMER_BINDING_ID, so the relation is an EXPLICIT SUPPLIED
`ConsumerBindingRecord` (CBID -> consumer, request id, manifest/dataset binding id) registered against the identity this Gateway's final store actually issued; with no record the request is HELD (`OUTCOME_REQUEST_CONSUMER_BINDING_NOT_CORRELATED`). The record's source (the H1 issuer) is unadmitted: nothing here issues a CBID.
Tracker->FW OUTCOME / TARGET series REQUEST -> RETURN caller (H3 owner path; generic, candidate). A request is accepted only for an FW consumer binding for which THIS Gateway already issued an FW window outcome (the consumer binding id comes from the issued identity and must equal the package's CONSUMER_BINDING_ID);
the return is the H3 structural decision (`gateway.outcome_series.evaluate`), recorded IMMUTABLY per (request id): a retry with the same package returns the STORED return and never re-evaluates (a later context cannot flip it), a different package under the same request id refuses.
`delivered` is ALWAYS False: H3 authorization inputs (authorized segments, sealed regions, unseal resolver, applicability, boundary convention) are caller-supplied UNADMITTED, and the real per-field instances (SEGMENT_REF, KNOWABLE_AT, ADMISSIBILITY_STATE derivations) are held (`HELD_FIELDS`, the exact descriptor-binding statuses). Nothing here releases data, appoints an owner or is a Gateway delivery."""
import json
from dataclasses import dataclass
from ..errors import Refusal
from ..gateway import outcome_series as H
from ..gateway.exact_content import same as _same_content, exact_equal
from ..gateway.contracts import Binding
HELD_FIELDS = ("SEGMENT_REF", "KNOWABLE_AT", "ADMISSIBILITY_STATE")
@dataclass(frozen=True)
class ConsumerBindingRecord:
    consumer_binding_id: str; consumer_id: str; request_id: str; manifest_or_dataset_binding_id: str
@dataclass(frozen=True)
class OutcomeReturn:
    request_id: str; consumer_binding_id: str; series_id: str; outcome_package_hash: str; decision: H.H3Decision; delivered: bool = False; held_fields: tuple = HELD_FIELDS
class OutcomeSeriesDesk:
    def __init__(self, gateway, *, currentness=None, ledgers=None, issuer=None):
        if (currentness is None) != (ledgers is None) or (currentness is not None and not (isinstance(ledgers, tuple) and len(ledgers) == 2 and currentness.bound_to(*ledgers))): raise Refusal("currentness", code="FW_CURRENTNESS_GATE_NOT_BOUND_TO_SUPPLIED_LEDGERS")      # R56: gate and the SUPPLIED owning (datasets, generations) ledgers travel together; which FW-owned ledger instances these are is HELD
        if issuer is not None and not issuer.bound_to(gateway): raise Refusal("issuer", code="FW_ISSUER_NOT_BOUND_TO_THIS_ROUTES_GATEWAY")
        self._iss = issuer                                      # R56: optional gateway.response_issue.ResponseIssuer; request() then requires the issued package + correlation context
        self._cur = currentness; self.last_currentness_held = (); self._g = gateway; self._r = {}; self._cb = {}; self._h1 = {}; self._alias = {}; self._by_req = {}
    def _check_binding(self, rec, identity):
        """every validation of register_consumer_binding with NO effect: malformed record, the issued FW window identity, CBID immutability, one CBID per request. Returns None."""
        fs = getattr(self._g, "final_store", None)
        if not (isinstance(rec, ConsumerBindingRecord) and all(isinstance(x, str) and x for x in (rec.consumer_binding_id, rec.consumer_id, rec.request_id, rec.manifest_or_dataset_binding_id))): raise Refusal("record", code="CONSUMER_BINDING_RECORD_MALFORMED")
        if fs is None or rec.consumer_id != "FW" or fs.identity_of("FW", rec.request_id) != identity or getattr(identity, "consumer_id", None) != "FW" or identity.manifest_or_dataset_binding_id != rec.manifest_or_dataset_binding_id: raise Refusal(rec.consumer_binding_id, code="CONSUMER_BINDING_NOT_THE_ISSUED_WINDOW_IDENTITY")
        old = self._cb.get(rec.consumer_binding_id)
        if old is not None and not exact_equal(old, rec): raise Refusal(rec.consumer_binding_id, code="CONSUMER_BINDING_IMMUTABLE")
        other = self._by_req.get(rec.request_id)
        if other is not None and other != rec.consumer_binding_id: raise Refusal(rec.request_id, code="CONSUMER_BINDING_REQUEST_ALREADY_CORRELATED")
    def register_consumer_binding(self, rec, *, identity):
        """Correlate an H1 CONSUMER_BINDING_ID with the identity (and its MANIFEST_OR_DATASET_BINDING_ID) this Gateway's final store issued for an FW window request. Immutable per CBID and per (consumer, request): a foreign CBID, a different request, or a different manifest binding id refuses; an identical retry is idempotent."""
        self._check_binding(rec, identity)
        self._cb[rec.consumer_binding_id] = rec; self._by_req[rec.request_id] = rec.consumer_binding_id; return rec
    def register_request_alias(self, alias_request_id, of_request_id, *, identity):
        """EXPLICIT alias association: a new request id issued to the SAME final window identity is correlated to the CBID registered under the ORIGINAL request. The H1 / final binding object / pin are not touched (the original unchanged H1 keeps naming the original request); a request the identity was not issued, another identity's request, or an unregistered original refuse."""
        fs = getattr(self._g, "final_store", None)
        if fs is None or not all(isinstance(x, str) and x for x in (alias_request_id, of_request_id)) or alias_request_id == of_request_id: raise Refusal(str(alias_request_id), code="REQUEST_ALIAS_INVALID")
        if fs.identity_of("FW", of_request_id) != identity or fs.identity_of("FW", alias_request_id) != identity: raise Refusal(alias_request_id, code="REQUEST_ALIAS_NOT_THE_SAME_ISSUED_IDENTITY")
        cbid = self._by_req.get(of_request_id)
        if cbid is None or self._cb[cbid].request_id != of_request_id: raise Refusal(of_request_id, code="REQUEST_ALIAS_ORIGINAL_NOT_REGISTERED")
        if self._by_req.get(alias_request_id) not in (None, cbid) or self._alias.get(alias_request_id) not in (None, (cbid, of_request_id)): raise Refusal(alias_request_id, code="REQUEST_ALIAS_ALREADY_CORRELATED")
        self._alias[alias_request_id] = (cbid, of_request_id); return self._cb[cbid]
    def register_h1(self, h1, *, identity):
        """R50: the typed H1 CONSUMER_BINDING record is the source of the CBID relation (never a loose string triple): the record must be a TypedH1 for the FW consumer; its own MANIFEST_OR_DATASET_BINDING_ID must equal the issued identity's. Same immutability rules as register_consumer_binding."""
        from ..gateway.h1_record import TypedH1
        if not isinstance(h1, TypedH1): raise Refusal(type(h1).__name__, code="H1_RECORD_NOT_TYPED")
        if h1.fields["CONSUMER_ID"] != "FW": raise Refusal(h1.fields["CONSUMER_ID"], code="CONSUMER_BINDING_NOT_THE_ISSUED_WINDOW_IDENTITY")
        rec = h1.correlation(identity); cbid = h1.fields["CONSUMER_BINDING_ID"]
        self._check_binding(rec, identity)                                                                          # E09-M1 ORDER: every validation (issued window identity, correlation, CBID/request immutability, desk H1 immutability, pin readback) happens BEFORE any final-registry effect
        if not isinstance(self._g.final_store.outcome_for(identity), Binding): raise Refusal(cbid, code="CONSUMER_BINDING_REQUIRES_AN_ISSUED_DELIVERY")      # R56 Root237/243: ONLY the final typed H1 record (and its registry effect) needs an actual issued delivery; the legacy loose in-memory register_consumer_binding association is unchanged (a later request still refuses a non-Binding)
        old = self._h1.get(cbid)
        if old is not None and old != h1: raise Refusal(cbid, code="CONSUMER_BINDING_H1_CONTENT_IMMUTABLE")           # one final immutable binding per CBID in this desk; a second payload is refused unless identical
        pin = getattr(self._g, "final_store", None) and self._g.final_store.pin_of(identity)
        if pin and isinstance(pin[-1], dict) and "H1" in pin[-1] and not _same_content(pin[-1]["H1"], h1.thaw()): raise Refusal(cbid, code="CONSUMER_BINDING_H1_NOT_THE_RESOLVED_ONE")   # and it must be the H1 the window identity was resolved with (durable pin, survives restart)
        reg = getattr(self._g, "binding_registry", None)
        if reg is not None: reg.register(h1)                                                                      # the ONLY registry effect, after all validation; a conflicting final refuses here and leaves the desk unchanged
        self._cb[rec.consumer_binding_id] = rec; self._by_req[rec.request_id] = rec.consumer_binding_id; self._h1[cbid] = h1; return rec
    def request(self, request_id, pkg, ctx, *, identity, consumer_h1=None, context_h2=None, currentness_observation=None, currentness_use=None, response_package=None, response_context=None):
        if not isinstance(pkg, H.OutcomeSeriesPackage) or not isinstance(request_id, str) or not request_id: raise Refusal("request", code="OUTCOME_REQUEST_MALFORMED")
        fs = getattr(self._g, "final_store", None)
        if fs is None: raise Refusal("final store", code="OUTCOME_REQUEST_NO_WINDOW_STORE")
        if fs.identity_of("FW", request_id) != identity or getattr(identity, "consumer_id", None) != "FW": raise Refusal(request_id, code="OUTCOME_REQUEST_NOT_ISSUED_TO_FW_WINDOW")
        rec = self._cb.get(pkg.consumer_binding_id)
        if rec is None: raise Refusal(str(pkg.consumer_binding_id), code="OUTCOME_REQUEST_CONSUMER_BINDING_NOT_CORRELATED")           # HELD: no H1 CBID relation supplied (never derived from the manifest binding id)
        al = self._alias.get(request_id)                                                                            # explicit alias association only (never inferred)
        if (rec.request_id != request_id and al != (pkg.consumer_binding_id, rec.request_id)) or rec.consumer_id != "FW" or rec.manifest_or_dataset_binding_id != identity.manifest_or_dataset_binding_id: raise Refusal(request_id, code="OUTCOME_REQUEST_CONSUMER_BINDING_FOR_DIFFERENT_WINDOW")
        issued = self._g.outcome(request_id, "FW")
        if not isinstance(issued, Binding): raise Refusal(request_id, code="OUTCOME_REQUEST_WINDOW_OUTCOME_NOT_A_BINDING")        # a non-delivery window outcome can never carry an outcome series
        if self._iss is not None: self._iss.readback(request_id, "FW", response_package, response_context, issued)      # R56: issued-package readback incl. membership of THIS route's window outcome, BEFORE any effect (replays included)
        cb = self._g.context_readback(request_id, identity, consumer_h1, context_h2, None if al is None else al[1])                          # R55: ALWAYS read back; whether context is required is decided by the issued identity's pin, not by the caller supplying arguments
        if cb: raise Refusal(request_id, code=cb[0])
        if self._cur is not None:                                                                            # R56 (Blueprint p818-819): read-serving (including an idempotent replay) needs a current revocation observation for THIS consumer/use/binding
            cbk, _ch = self._cur.check(currentness_observation, "FW", currentness_use, identity.manifest_or_dataset_binding_id, None)
            if cbk: raise Refusal(request_id, code=cbk[0])
            self.last_currentness_held = _ch
        old = self._r.get(request_id)
        if old is not None:
            if not exact_equal(old[0], pkg): raise Refusal(request_id, code="OUTCOME_REQUEST_IMMUTABLE")      # R58: exact content, not Python ==
            return old[1]
        out = OutcomeReturn(request_id, pkg.consumer_binding_id, pkg.series_id, pkg.outcome_package_hash, H.evaluate(pkg, ctx))
        self._r[request_id] = (pkg, out); return out
    def return_for(self, request_id): e = self._r.get(request_id); return None if e is None else e[1]
