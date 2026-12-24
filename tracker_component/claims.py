import copy
import functools
import inspect
import threading
from .journal_port import HeadMismatch, JournalWriteRejected
from .order import (ConstructionOrder, TrustAnchor, CLAIM_BOUND, CLAIM_CONSUMED,
                    CLAIM_RELEASED, ORDER_ISSUED, ORDER_REVOKED, ORDER_PROVENANCE)
from .projection import Projection
from .lookup_adapter import construction_gate, PROCEED, INCOMPLETE_LOOKUP, DUPLICATE_OR_NEAR

FINAL = frozenset({"ACCEPT_FOR_REGISTRY", "REUSE_EXISTING"})      # final report verdicts: the order's accepted/reused effect (R7 s5)

class Refusal(Exception):
    def __init__(self, code: str, detail: str = ""):
        super().__init__("%s %s" % (code, detail))
        self.code = code

# Operation/subject/build/package/report references a candidate rejection receipt may carry. Scalars only, bounded: no artifact, payload, free text, deadline or port object is ever copied.
_IDENT_ARGS = ("subject_key", "request_id", "order_id", "claim_id", "build_id", "package_id", "package_hash", "report_id", "report_hash", "prior_report_hash", "creation_request_id",
               "old_creation_id", "new_creation_id", "builder_grant", "origin_grant", "grant_id", "role", "correction_parent", "verdict")
_MAX_REF = 256


def _ref(v):
    """A detached, bounded copy of one scalar reference, or None when the value is not a plain bounded scalar (then it is simply omitted: a receipt never aliases or copies a caller object)."""
    if isinstance(v, bool) or v is None or not isinstance(v, (str, int)):
        return None
    if isinstance(v, str) and len(v) > _MAX_REF:
        return None
    return v


def _recorded(op):
    """R56 (SIFP Durable Coordination Addendum s3: accepted AND rejected transitions are preserved): OPT-IN, SUPPLIED-SINK plumbing. When `rejected_transition_sink` was supplied, an ATTEMPTED transition that is
    refused (a Refusal or a journal exception typed `JournalWriteRejected`, e.g. the real StaleFence) is handed to the sink as a plain candidate dict BEFORE the refusal propagates unchanged. This invents NO wire format, canonic
    or custody: the record is INTERNAL (AUTHORITATIVE=False), the carrier/readback/retention/authority are SUPPLIED by the caller, nothing is appended to the journal, and with no sink nothing changes. `stage` = AT_HEAD when
    the refusal arose after a HEAD basis was pinned (state-verified attempt), PRE_VALIDATION otherwise. R57 Segment E: ONE receipt per OUTERMOST public operation (a nested wrapped call, e.g. replace_creation -> reserve or
    revoke_grant -> settle, adds none and is named in `via`); CAS retries inside one operation yield ONE receipt for the FINAL refusal, with the last pinned basis; `journal_writes` counts the appends this operation had already
    made when it was refused (a partial effect is visible, a success is never reported); exact replay and reads raise nothing and record nothing. A synthetic receipt is not proven durable retention and is not the R7
    authenticated authoritative-audit operation."""
    def deco(fn):
        sig = inspect.signature(fn)
        @functools.wraps(fn)
        def wrapper(self, *a, **k):
            with self._lock:      # R57: one instance = one serialised caller at a time (re-entrant): receipt depth/pinned/writes and the projection are per-instance mutable state
                return _recorded_body(self, op, sig, fn, a, k)
        wrapper.__serialized__ = True
        return wrapper
    return deco


def _serial(fn):
    """R57: serialise one PUBLIC operation or read of a service instance (re-entrant). Separate instances over one journal stay independent and race only through the journal's CAS."""
    @functools.wraps(fn)
    def wrapper(self, *a, **k):
        with self._lock:
            return fn(self, *a, **k)
    wrapper.__serialized__ = True
    return wrapper


def _recorded_body(self, op, sig, fn, a, k):
    if self._rej is None:
        return fn(self, *a, **k)
    outer = self._rdepth == 0
    if outer:
        self._pinned = None; self._writes = 0
    self._rdepth += 1
    try:
        return fn(self, *a, **k)
    except Exception as e:
        if not isinstance(e, (Refusal, JournalWriteRejected)):
            raise
        if not outer:
            if getattr(e, "_rej_via", None) is None:
                try: e._rej_via = op
                except Exception: pass
            raise
        err = e
    finally:
        self._rdepth -= 1
    try:
        bound = sig.bind(self, *a, **k).arguments
    except TypeError:
        bound = {}
    rec = {"transition": op, "result": "REJECTED", "code": getattr(err, "code", type(err).__name__),
           "stage": "AT_HEAD" if self._pinned is not None else "PRE_VALIDATION",
           "head_seq": self._pinned, "journal_epoch": _epoch_of(self._j), "journal_writes": self._writes, "AUTHORITATIVE": False}
    if getattr(err, "_rej_via", None) is not None:
        rec["via"] = err._rej_via
    for n in _IDENT_ARGS:
        if n in bound and _ref(bound[n]) is not None: rec[n] = _ref(bound[n])
    if "order" in bound and hasattr(bound["order"], "order_id") and _ref(bound["order"].order_id) is not None: rec["order_id"] = bound["order"].order_id
    try:
        self._rej(rec)
    except Exception as sink_err:
        r = Refusal("REJECTION_SINK_RAISED", repr(err)); r.original_code = rec["code"]      # the original failure stays named; no registry effect is implied
        raise r from sink_err
    raise err


def _epoch_of(journal):
    try:
        v = journal.epoch
        return v() if callable(v) else v
    except Exception:
        return None


def _coherent(p, order_constraints):
    """R118 (item 2): an association is used only when its OUTER requester_id / requester_type / target_consumer, its recorded constraints (PURPOSE_STATEMENT, SCOPE vs the order's) and its NESTED intent agree, typed and exactly. Present fields only: a valid minimal legacy entry (no constraints key) is unchanged."""
    it = p.get("intent"); cs = p.get("constraints")
    if type(it) is not dict: return False
    for outer, key in (("requester_id", "REQUESTER_ID"), ("requester_type", "REQUESTER_TYPE"), ("target_consumer", "TARGET_CONSUMER")):
        if outer in p and (key not in it or type(p[outer]) is not type(it[key]) or p[outer] != it[key]): return False
    if cs is not None:
        if type(cs) is not dict: return False
        for key in ("REQUESTER_ID", "REQUESTER_TYPE", "TARGET_CONSUMER", "PURPOSE_STATEMENT"):
            if key in cs and key in it and (type(cs[key]) is not type(it[key]) or cs[key] != it[key]): return False
        if order_constraints is not None and "SCOPE" in cs and "SCOPE" in order_constraints and (type(cs["SCOPE"]) is not type(order_constraints["SCOPE"]) or cs["SCOPE"] != order_constraints["SCOPE"]): return False
    return True

_ASSOC_REQUIRED = ("intent", "authority")
_ASSOC_OUTER = ("requester_id", "requester_type", "target_consumer")

def _teq(a, b) -> bool:
    """typed recursive equality (1 != 1.0 != True; exact container types; dict key sets equal); never raises"""
    if type(a) is not type(b): return False
    if type(a) is dict: return set(a) == set(b) and all(_teq(a[k], b[k]) for k in a)
    if type(a) in (list, tuple): return len(a) == len(b) and all(_teq(x, y) for x, y in zip(a, b))
    return a == b

def association_exact(p, ctx) -> bool:
    """R119 (item 2): a stored association is the EXACT retry of `ctx` when every field it carries equals ctx's (typed, canonical bytes) and it carries the required `intent` and `authority`. The OPTIONAL legacy fields (the outer requester keys and `constraints`) may be absent without being a mismatch; an extra key, a differing value or a missing required field is."""
    if type(p) is not dict: return False
    q = {k: v for k, v in p.items() if k not in ("seq", "order_id")}
    if any(k not in q for k in _ASSOC_REQUIRED) or any(k not in ctx for k in q): return False
    try: return all(_teq(q[k], ctx[k]) for k in q)
    except Exception: return False

def association_state(entries, ctx) -> str:
    """R119 (item 2): 'NEW' (no stored entry concerns this request), 'EXACT' (every entry that does is an exact retry) or 'CONFLICT' (some entry carries this request's nested intent or outer requester but is NOT an exact association: absent/other authority, another outer field, ...). Entries about other intents and requesters are unrelated and never block. A conflict is reviewed, never answered idempotently and never overwritten by appending a clean record."""
    mine = False; bad = False
    for p in entries:
        if type(p) is not dict: continue
        try:
            same_intent = type(p.get("intent")) is dict and _teq(p["intent"], ctx["intent"])
            same_req = "requester_id" in p and _teq(p["requester_id"], ctx["requester_id"]) and not _coherent(p, None)      # R120: a requester's OTHER, self-coherent intents are not this request's history; only an entry that names this requester on the outside while contradicting itself is
        except Exception: same_intent = same_req = True      # an entry that cannot be compared is not provably unrelated: reviewed
        if not (same_intent or same_req): continue
        mine = True
        if not association_exact(p, ctx): bad = True
    return "CONFLICT" if bad else ("EXACT" if mine else "NEW")

class ClaimService:
    """Authority = journal records verified immediately before each commit
    (compare-and-append on the journal head). No caller-supplied authority."""
    def __init__(self, journal, anchor: TrustAnchor, max_fence_retries: int = 3, rejected_transition_sink=None):
        self._j = journal
        self._rej = rejected_transition_sink
        self._pinned = None
        self._lock = threading.RLock()                     # R57: per-instance re-entrant serialisation of every public operation/read
        self._rdepth = 0                                   # R57 Segment E: nesting depth of wrapped public operations (receipts only at depth 0)
        self._writes = 0                                   # appends made by the current outermost operation
        self._anchor = anchor
        self._p = Projection()
        self._max = max_fence_retries

    # -- R7 PROPOSED terminal rule on the ONE authority route (R49): derived from the same HEAD, so every ClaimService/ReplicaLifecycle/pipeline caller sees it --
    def _order_grant_revoked(self, order_id, issued_by):
        gr, roles = self._p.grants_revoked, self._p.grant_roles
        if issued_by in gr and roles.get(issued_by) == "issuer":
            return True
        return any(a["order_id"] == order_id and a["builder_grant"] in gr and roles.get(a["builder_grant"]) == "builder" for a in self._p.attempts.values())

    def _order_terminal(self, order_id):
        return any(c["order_id"] == order_id and c["state"] == "CONSUMED" for c in self._p.claims.values())

    def _order_final(self, order_id):
        """R7 s5 (selected, replica scope): an order any of whose attempts holds a FINAL (accept/reuse) report disposition is ACCEPTED/REUSED, i.e. audit-only: no new effect, no revocation or release that
        would relabel accepted history. Read from the same journal projection by every entry point (ClaimService and ReplicaLifecycle). Deliberately SEPARATE from `_order_terminal` (consumed claim): that one
        also relaxes the grant-revocation check in `_verify_order`, and a final order must never become freshly authorizing through it. The consume path stays separately governed."""
        return any(d["verdict"] in FINAL and (self._p.attempts.get(d["build_id"]) or {}).get("order_id") == order_id
                   for dd in self._p.dispositions.values() for d in dd)

    def _review_pending(self, order_id, exclude_package=None):
        """R7 s3 / R4 G3 REVIEW_PENDING: an ADMITTED attempt of this order holds a package whose CURRENT report is REVIEW_REQUIRED and whose review is not yet decided.
        A rejected or FENCED (claim no longer BOUND) attempt no longer pends: its review is moot, and a corrective linked attempt (s29) must not be deadlocked."""
        live = {a["build_id"] for a in self._p.attempts.values() if a["order_id"] == order_id and self._attempt_live(a)}
        for pid, ds in self._p.dispositions.items():
            if pid == exclude_package or not ds or ds[0]["build_id"] not in live:
                continue
            if ds[-1]["verdict"] == "REVIEW_REQUIRED" and (pid, ds[-1]["report_hash"]) not in self._p.reviews:
                return pid
        return None

    def _attempt_live(self, a):
        """A reservation is LIVE only while its attempt is ADMITTED and its own claim is still BOUND. A released/abandoned/consumed claim fences it (R7 s3); it then neither pends a review nor blocks a fresh claim's admission.
        Pure read of the CURRENT projection: callers pin one basis first."""
        c = self._p.claims.get(a["claim_id"])
        return a["state"] == "ADMITTED" and c is not None and c["state"] == "BOUND"

    def _order_state_at(self, order_id, head_seq):
        """ONE-basis derived order label (R7 s3/s5). ACCEPTED (consumed or final disposition) wins: accepted history is immutable. Then REVOKED (explicit or grant-derived), EXPIRED, REVIEW_PENDING, else OPEN.
        A released claim does NOT make an order terminal: the pipeline releases a claim on every failed intake and retries the same order (G1 permits a standalone release); no source operation here records an order CLOSED.
        Returns (state, order_or_None); an unanchored/mismatched order raises like `_verify_order`."""
        if order_id not in self._p.orders:
            raise Refusal("NO_ORDER", order_id)
        if self._order_audit_only(order_id):
            return "ACCEPTED", None
        try:
            order = self._verify_order(order_id, None, head_seq)
        except Refusal as e:
            if e.code in ("ORDER_REVOKED", "ORDER_REVOKED_BY_GRANT"): return "REVOKED", None
            if e.code == "ORDER_EXPIRED": return "EXPIRED", None
            raise
        return ("REVIEW_PENDING" if self._review_pending(order_id) is not None else "OPEN"), order

    @_serial
    def order_lifecycle_state(self, order_id: str) -> str:
        """Read-only derived label at ONE pinned basis. Confers no authority; `verified_order` is unchanged (accepted history stays readable)."""
        return self._order_state_at(order_id, self._basis().seq)[0]

    @_serial
    def verified_open_order(self, order_id: str):
        """The order only if, at ONE pinned basis, it verifies (anchored, unrevoked incl. grant-derived, unexpired) AND is OPEN (not accepted, not review-pending). Read-time validation for a candidate gate that starts nothing:
        it is NOT an atomic work-admission proof (a later append can still change the state; admission re-verifies at its own CAS). Raises Refusal like `verified_order`; ORDER_NOT_OPEN carries the state."""
        head = self._basis()
        order = self._verify_order(order_id, None, head.seq)
        st, _ = self._order_state_at(order_id, head.seq)
        if st != "OPEN":
            raise Refusal("ORDER_NOT_OPEN", st)
        return self._with_associations(order)

    def _order_audit_only(self, order_id):
        return self._order_terminal(order_id) or self._order_final(order_id)

    # -- verification, always against the synced journal view ---------------
    def _verify_order(self, order_id: str, subject_key, head_seq: int) -> ConstructionOrder:
        raw = self._p.orders.get(order_id)
        if raw is None:
            raise Refusal("NO_ORDER", order_id)
        order = ConstructionOrder.from_body(copy.deepcopy(raw))      # detached copy: never alias the projection cache
        if order_id in self._p.revoked:
            raise Refusal("ORDER_REVOKED", order_id)
        if order.issued_by not in self._anchor.issuer_ids:
            raise Refusal("ISSUER_NOT_ANCHORED", order.issued_by)
        if order.source_binding_hash != self._anchor.source_binding_hash:
            raise Refusal("SOURCE_BINDING_MISMATCH")
        if subject_key is not None and order.subject_key != subject_key:
            raise Refusal("ORDER_SUBJECT_MISMATCH")
        if order.valid_until_seq is not None and head_seq > order.valid_until_seq:
            raise Refusal("ORDER_EXPIRED", order_id)
        if not self._order_terminal(order_id) and self._order_grant_revoked(order_id, order.issued_by):
            raise Refusal("ORDER_REVOKED_BY_GRANT", order_id)
        return order

    def _basis(self):
        """R50: the pinned conditional build basis. Sync, read HEAD, and require the projection seq/hash to EQUAL that HEAD; otherwise resync and re-read. Never build from a projection older than
        the HEAD that will guard the append (the CAS only guards changes AFTER this basis). Non-converging => refuse closed. No cross-HEAD atomicity is claimed."""
        for _ in range(self._max):
            self._p.sync(self._j)
            head = self._j.head()
            if head.seq == self._p.seq and head.hash == self._p.hash:
                self._pinned = head.seq
                return head
        raise Refusal("FENCE_RACE_EXHAUSTED", "projection never matched HEAD")

    @property
    def _tl(self):
        t = self.__dict__.get('_tl_obj')
        if t is None:
            import threading; t = self.__dict__.setdefault('_tl_obj', threading.local())
        return t
    @_serial
    def commit_authorship(self):
        """'WON' | 'OBSERVED' | 'INDETERMINATE' for the LAST commit made by THIS thread through this service (set fresh by every commit); None if this thread has committed nothing."""
        return getattr(self._tl, 'authorship', None)
    def _commit(self, build):
        """build(head) verifies against self._p AT that exact head and returns (kind, body); retried on head race. Every builder re-checks its own state/idempotency on each retry."""
        for _ in range(self._max):
            head = self._basis()
            kind, body = build(head)
            if kind is None:
                return None
            try:
                _ap = getattr(self._j, "append_status", None)
                if callable(_ap): rec, st = _ap(head, kind, body)
                else: rec, st = self._j.append(head, kind, body), "INDETERMINATE"      # R107: a journal that cannot say who won is INDETERMINATE, never assumed to be the winner
            except HeadMismatch:
                continue
            self._p.apply(rec); self._writes += 1
            self._tl.authorship = st      # R107: per-thread, re-set by EVERY commit, operation-bound (no mutable service attribute)
            return rec
        raise Refusal("FENCE_RACE_EXHAUSTED")

    # -- public operations ----------------------------------------------------
    @_recorded("ISSUE_ORDER")
    def issue_order(self, order: ConstructionOrder):
        """Appends an ORDER_ISSUED record. Who may append is the journal backend's access
        control plus anchor verification at use; issuing is not itself authority."""
        def build(head):
            if order.order_id in self._p.orders:
                raise Refusal("ORDER_ID_EXISTS", order.order_id)
            return ORDER_ISSUED, order.to_body()
        return self._commit(build)

    @_recorded("ATTACH_PROVENANCE")
    def attach_provenance(self, order_id: str, entry: dict, *, guard: bool = False):
        """Appends ORDER_PROVENANCE: another requester/consumer asked for the same candidate. Never changes the order or its constraints. R119: with `guard` the stored history for this request is classified AT THIS HEAD inside the append decision (an exact retry writes nothing, a conflicting same-intent/requester entry raises ORDER_ASSOCIATION_HISTORY_CONFLICT before any append), so a conflicting entry landing between the caller's read and this append is seen here."""
        def build(head):
            if order_id not in self._p.orders:
                raise Refusal("NO_ORDER", order_id)
            self._verify_order(order_id, None, head.seq)
            if guard:
                st = association_state(self._p.order_prov.get(order_id, []), entry)
                if st == "CONFLICT": raise Refusal("ORDER_ASSOCIATION_HISTORY_CONFLICT", order_id)
                if st == "EXACT": return None, None      # R106: the ACTIVE check happens inside the append decision at THIS head (revoked, expired or un-anchored: no new association); a revoke landing between the caller's read and this append is seen here, and on a head race the retry re-evaluates it
            body = dict(entry, order_id=order_id)
            for p in self._p.order_prov.get(order_id, []):
                if {k: v for k, v in p.items() if k != "seq"} == body: return None, None      # R106: the EXACT retry decision is atomic with the append: an identical association already at this head is never written twice (two instances racing append one)
            return ORDER_PROVENANCE, body
        return self._commit(build)

    @_serial
    def order(self, order_id: str):
        """Fresh-synced copy of the journaled order row, or None. Reading is not verification."""
        self._p.sync(self._j)
        o = self._p.orders.get(order_id)
        return None if o is None else copy.deepcopy(o)       # detached: a caller mutating nested constraints never changes the cached projection

    @_serial
    def order_provenance(self, order_id: str):
        self._p.sync(self._j)
        return [copy.deepcopy(x) for x in self._p.order_prov.get(order_id, [])]

    @_serial
    def verified_order(self, order_id: str):
        """The order if it verifies NOW on the synced journal (anchored issuer, anchored source binding, not revoked, not expired); raises Refusal otherwise. Subject is not checked: the content subject is not yet known at build start."""
        return self._with_associations(self._verify_order(order_id, None, self._basis().seq))

    def _with_associations(self, order):
        """R106: a DETACHED view of the verified order whose `constraints` also carry `ORDER_ASSOCIATIONS` (the declared intent of every attached provenance entry). Nothing is stored under that key; internal verification paths do not use this view."""
        import dataclasses
        if order.constraints is None: return order
        auth = {"issued_by": order.issued_by, "source_binding_hash": order.source_binding_hash, "valid_until_seq": order.valid_until_seq}
        entries = self._p.order_prov.get(order.order_id, [])
        def valid(p): return type(p) is dict and type(p.get("intent")) is dict and p.get("authority") == auth and type(p["authority"].get("valid_until_seq")) is type(auth["valid_until_seq"]) and _coherent(p, order.constraints)
        def contested(p):      # R120 (item 2): ALL stored history for this intent is read at this ONE head; a stored entry that concerns the intent but is not itself a valid association (another authority, a contradicting outer field or constraints) makes the intent UNUSABLE, never silently usable through an older matching row
            for r in entries:
                if r is p or type(r) is not dict or valid(r): continue
                try:
                    if (type(r.get("intent")) is dict and _teq(r["intent"], p["intent"])) or ("requester_id" in r and not _coherent(r, order.constraints) and _teq(r["requester_id"], p["intent"].get("REQUESTER_ID"))): return True
                except Exception: return True
            return False
        ints = [copy.deepcopy(p["intent"]) for p in entries if valid(p) and not contested(p)]      # R115 (02a/b): an association is AUTHORISED for use only when it was attached under EXACTLY this order's authority (issuer, source binding, validity bound); an entry without an authority record, or under another one, is audit-only history and never authorises a package
        return dataclasses.replace(order, constraints=dict(order.constraints, ORDER_ASSOCIATIONS=ints))

    @_recorded("REVOKE_ORDER")
    def revoke_order(self, order_id: str, reason: str):
        def build(head):
            if order_id not in self._p.orders:
                raise Refusal("NO_ORDER", order_id)
            if self._order_audit_only(order_id):
                raise Refusal("ORDER_TERMINAL_AUDIT_ONLY", order_id)      # accepted/reused/consumed history is immutable; one terminal disposition per order
            return ORDER_REVOKED, {"order_id": order_id, "reason": reason}
        return self._commit(build)

    @_recorded("RESERVE")
    def reserve(self, *, subject_key: str, request_id: str, order_id: str, lookup_outcome):
        gate = construction_gate(lookup_outcome)
        if gate == INCOMPLETE_LOOKUP:
            raise Refusal("INCOMPLETE_LOOKUP")
        if gate == DUPLICATE_OR_NEAR:
            raise Refusal("DUPLICATE_OR_NEAR")
        claim_id = "CLAIM:" + request_id
        existing = None

        def build(head):
            nonlocal existing
            existing = None
            self._verify_order(order_id, subject_key, head.seq)
            prior = self._p.request_claim.get(request_id)
            if prior is not None:
                c = self._p.claims[prior]
                if c["subject_key"] != subject_key or c["order_id"] != order_id:
                    raise Refusal("REQUEST_ID_CONFLICT", request_id)
                existing = c
                return None, None
            if subject_key in self._p.subject_claim:
                raise Refusal("SUBJECT_ALREADY_CLAIMED", subject_key)
            return CLAIM_BOUND, {"claim_id": claim_id, "subject_key": subject_key,
                                 "request_id": request_id, "order_id": order_id,
                                 "bound_at_head_seq": head.seq}
        # idempotent replay path: no append when an identical live claim exists
        build(self._basis())
        if existing is not None:
            return copy.deepcopy(existing)
        self._commit(build)
        if existing is not None:
            return copy.deepcopy(existing)
        return copy.deepcopy(self._p.claims[claim_id])

    @_recorded("CONSUME")
    def consume(self, claim_id: str, identity_ref: str):
        def build(head):
            c = self._p.claims.get(claim_id)
            if c is None:
                raise Refusal("CLAIM_NOT_FOUND", claim_id)
            if c["state"] != "BOUND":
                raise Refusal("CLAIM_NOT_BOUND", c["state"])
            self._verify_order(c["order_id"], c["subject_key"], head.seq)
            if self._review_pending(c["order_id"]) is not None:
                raise Refusal("ORDER_REVIEW_PENDING", c["order_id"])      # R7 s3: review pauses new admission/acceptance (a consume is the acceptance witness)
            return CLAIM_CONSUMED, {"claim_id": claim_id, "identity_ref": identity_ref,
                                    "verified_at_head_seq": head.seq}
        self._commit(build)
        return copy.deepcopy(self._p.claims[claim_id])

    @_recorded("RELEASE")
    def release(self, claim_id: str, reason: str):
        def build(head):
            c = self._p.claims.get(claim_id)
            if c is None:
                raise Refusal("CLAIM_NOT_FOUND", claim_id)
            if c["state"] != "BOUND":
                raise Refusal("CLAIM_NOT_BOUND", c["state"])
            if self._order_final(c["order_id"]):
                raise Refusal("ORDER_TERMINAL_FINAL_DISPOSITION", c["order_id"])      # a released claim reads as an unsuccessful lineage: it must not relabel an accepted order (consume is the separate path)
            return CLAIM_RELEASED, {"claim_id": claim_id, "reason": reason}
        self._commit(build)
        return copy.deepcopy(self._p.claims[claim_id])

    @_serial
    def verify_projection(self):
        self._p.verify_against(self._j)

    @_serial
    def claim(self, claim_id: str):
        """Fresh-synced copy of a claim row, or None."""
        self._p.sync(self._j)
        c = self._p.claims.get(claim_id)
        return None if c is None else copy.deepcopy(c)

    @_serial
    def lineage(self, order_id: str, request_id: str = ""):
        """Read-only governed lineage for an order id / request id on the freshly synced journal: [] if none, else reasons (ORDER_ISSUED, ORDER_REVOKED, REQUEST_CLAIM_EXISTS).
        Used to refuse a caller-supplied 'no quant requested' flag that contradicts failed/revoked requested-build lineage (TR-06 / D8). Never authority."""
        self._p.sync(self._j)
        out = []
        if order_id in self._p.orders:
            out.append("ORDER_REVOKED" if order_id in self._p.revoked else "ORDER_ISSUED")
        if request_id and request_id in self._p.request_claim:
            out.append("REQUEST_CLAIM_EXISTS")
        return out

    @_serial
    def consumed_record(self, claim_id: str):
        """The journal record that consumed this claim (the exercised-authority witness), or None."""
        self._p.sync(self._j)
        for rec in self._j.read_from(1):
            if rec.kind == CLAIM_CONSUMED and rec.body().get("claim_id") == claim_id:
                return rec
        return None

    @_serial
    def claim_order_snapshot(self, subject_key: str, request_id: str):
        """R56 D1 shape, UNCHANGED (exact key set pinned by tests): see `claim_order_snapshot_state` for the same-head order state a consumer needs before treating a BOUND claim as eligibility."""
        snap = self.claim_order_snapshot_state(subject_key, request_id); snap.pop("order_state"); return snap

    @_serial
    def claim_order_snapshot_state(self, subject_key: str, request_id: str):
        """R57 WS1: `claim_order_snapshot` PLUS `order_state` (ACCEPTED/REVIEW_PENDING/OPEN) derived at the SAME head. R56 D1 text: the claim AND its verified order read from ONE pinned HEAD basis (never two separate syncs composed). Raises Refusal when no claim exists for exactly this subject/request or the order does not verify at that HEAD (revoked/expired/unanchored/subject mismatch).
        Returns detached copies: {head_seq, head_hash, claim, order}. Read-only; confers no authority (`authorizes` remains the only yes/no)."""
        head = self._basis()
        cid = self._p.subject_claim.get(subject_key); c = None if cid is None else self._p.claims.get(cid)
        if c is None or c["request_id"] != request_id: raise Refusal("NO_CLAIM_FOR_SUBJECT_REQUEST", subject_key)
        order = self._verify_order(c["order_id"], subject_key, head.seq)
        return {"head_seq": head.seq, "head_hash": head.hash, "claim": copy.deepcopy(c), "order": copy.deepcopy(order.to_body()),
                "order_state": self._order_state_at(c["order_id"], head.seq)[0]}      # same head: ACCEPTED/REVIEW_PENDING/OPEN; a consumer must not read a BOUND claim row as live eligibility

    @_serial
    def authorizes(self, subject_key: str, request_id: str) -> bool:
        """True only if, on the freshly synced journal, a BOUND claim for exactly this subject and request
        exists under an order that still verifies. Never raises: any doubt is False (fail-closed)."""
        try:
            head = self._basis()
            cid = self._p.subject_claim.get(subject_key)
            if cid is None:
                return False
            c = self._p.claims[cid]
            if c["state"] != "BOUND" or c["request_id"] != request_id:
                return False
            self._verify_order(c["order_id"], subject_key, head.seq)
            if self._order_state_at(c["order_id"], head.seq)[0] != "OPEN":
                return False      # D-E: an audit-only (final/consumed) or review-paused order supplies no fresh authorisation merely because its claim row is still BOUND
            return True
        except Exception:
            return False
