"""Generic Master Health V3 B0 PRODUCER over an OWNED FACT (candidate/SIM; Drive 1paXK6vPORaZ4QtQo3Vv3f49h7w2oHVt1-McSC2g6Bkk, B0 union, C anti-replay, D expectation, E local!=operational, H block!=control).
Path: owning journal fact read AS FOUND (`adapters.from_*`, SUBJECT-scoped) -> `OwnedFactReceipt` (exact subject + version + owning-journal basis + fact digest) -> readback of the SAME fact again (receipt must be reproduced) ->
live owning-head check (stale basis refused) -> SUPPLIED profile (every B0 slot is a supplied value/callable; none is defaulted or invented) -> `check_envelope` + producer-side anti-replay -> SUPPLIED idempotent sink commit with readback.
Nothing here is a Health service, a policy, a reason registry or Master authority: the envelope is labelled B0_CANDIDATE_UNADMITTED, carries NO DERIVED_OPERATIONAL_STATE (Master derives it) and a local fact is never promoted to operational state.
Real INSTANCES held: profile/policy ids and versions, critical set, reason registry/mapping, thresholds, producer identity and integrity binding, clock/time rules, sink. Fail closed on every missing/unbound/foreign/stale/mismatched fact or receipt."""
import copy, hashlib, json
from dataclasses import dataclass
from ..errors import Refusal
from . import adapters as AD, envelope as EN
from .profile_registry import HealthProfileRegistry, DOMAIN as PR_DOMAIN, _shape as PR_shape
from ..storage.byte_primitives import domain_hash

SLOTS = ("health_profile", "health_policy", "critical_set", "producer", "reason_for", "expectation_for", "times_for", "integrity_for", "event_id_for", "authority_state", "instrument_id", "schema_version", "known_schema_versions", "state_policy")
LABEL = "B0_CANDIDATE_UNADMITTED"
TIME_SLOTS = ("VALIDITY_EXPIRES_AT", "EFFECTIVE_ASOF", "AVAILABLE_ASOF", "EFFECTIVE_FROM", "EFFECTIVE_TO", "EFFECTIVE_FROM_BASIS", "LAST_VERIFIED_GOOD_AT")      # the ONLY fields the supplied time port may provide
PRODUCER_OWNED = tuple(EN.REQUIRED) + ("SUBJECT_VERSION_OR_HASH",)                  # the exact envelope key set this producer emits (no Master-only field: DERIVED_OPERATIONAL_STATE, INCIDENT_ROOT_CAUSE_REF, ACTION_CONSEQUENCE_REF)

def _canon(x):
    try: return json.dumps(x, sort_keys=True, allow_nan=False, separators=(",", ":"), default=lambda o: sorted(o) if isinstance(o, (set, frozenset)) else (_ for _ in ()).throw(TypeError(type(o).__name__)))
    except (TypeError, ValueError): raise Refusal("fact", code="B0_FACT_NOT_SERIALIZABLE")

def _same(a, b):
    """Exact, TYPE-SENSITIVE equality of two envelopes over exact JSON types (`envelope.exact_equal`): False != 0, 1 != True, 1 != 1.0, a tuple is not a list, a set is not a list, a list is not a dict; a side that is not exact JSON is never the same. Python `==` and serialize-then-compare are not used for an envelope comparison anywhere in this producer."""
    return EN.exact_equal(a, b)

@dataclass(frozen=True)
class OwnedFactReceipt:
    kind: str; subject: tuple; source_ref: str; basis: tuple; fact_digest: str
    def receipt_id(self): return hashlib.sha256(_canon([self.kind, list(self.subject), self.source_ref, [list(b) for b in self.basis], self.fact_digest]).encode()).hexdigest()

def receipt_of(obs, *, expected_subject) -> OwnedFactReceipt:
    """The receipt of ONE observation read from an owning record. Refuses an unreadable fact (facts None), an unscoped/global fact, and a subject that is not exactly the requested one (foreign)."""
    if not isinstance(obs, AD.HealthObservation): raise Refusal("obs", code="B0_NOT_AN_OWNED_FACT")
    if obs.facts is None: raise Refusal(obs.source_ref, code="B0_OWNED_FACT_UNREADABLE_HELD")
    if obs.scope != "SUBJECT" or not obs.subject: raise Refusal(obs.scope, code="B0_FACT_NOT_SUBJECT_SCOPED")
    if tuple(obs.subject) != tuple(expected_subject): raise Refusal(str(obs.subject), code="B0_FACT_SUBJECT_NOT_THE_REQUESTED")
    basis = tuple(obs.facts.get("pinned_heads", ()))
    if not basis: raise Refusal(obs.source_ref, code="B0_OWNED_FACT_BASIS_ABSENT_HELD")        # no owning-journal basis -> the fact cannot be shown current
    return OwnedFactReceipt(obs.kind, tuple(obs.subject), obs.source_ref, basis, hashlib.sha256(_canon(obs.facts).encode()).hexdigest())

class B0Producer:
    def __init__(self, profile, sink, *, journals, profile_resolver=None, profile_pin_of=None):
        if not callable(getattr(sink, "commit", None)) or not callable(getattr(sink, "readback", None)): raise Refusal("sink", code="B0_SINK_NOT_IDEMPOTENT_INTERFACE")
        if journals is None or not callable(getattr(journals, "journal", None)): raise Refusal("journals", code="B0_JOURNALS_PORT_MISSING")
        if profile_resolver is not None and not callable(profile_resolver): raise Refusal("profile_resolver", code="B0_PROFILE_RESOLVER_INVALID")
        if profile_pin_of is not None and not callable(profile_pin_of): raise Refusal("profile_pin_of", code="B0_PROFILE_PIN_PORT_INVALID")
        self._pin_of = profile_pin_of                                        # OPTIONAL SUPPLIED admitted-pin authority (id, version) -> pin; REQUIRED for any resolver that is not the checked HealthProfileRegistry.resolve_for_envelope (which pins from its OWN admission)
        self._pr = profile_resolver                                          # OPTIONAL SUPPLIED pinned-profile readback (e.g. HealthProfileRegistry.resolve_for_envelope); absent = the envelope's profile stays an explicitly UNADMITTED legacy candidate
        self._p, self._sink, self._js = dict(profile or {}), sink, journals; self._ar = EN.AntiReplay(); self._seq = {}; self._done = {}
    def _held(self):
        missing = [s for s in SLOTS if self._p.get(s) is None]
        if missing: raise Refusal(",".join(missing), code="B0_PROFILE_SLOT_HELD")
    def _live(self, receipt):
        for ns, seq, hh in receipt.basis:
            try: h = self._js.journal(ns).head()
            except Exception: raise Refusal(ns, code="B0_OWNING_JOURNAL_UNREADABLE_HELD")
            if (h.seq, h.hash) != (seq, hh): raise Refusal(ns, code="B0_OWNED_FACT_BASIS_STALE")
    def produce(self, reread, *, expected_subject):
        """`reread()` -> a fresh HealthObservation of the owning record (called TWICE: the receipt is the readback-agreed fact, not a single read)."""
        self._held()
        r1 = receipt_of(reread(), expected_subject=expected_subject); obs = reread(); r2 = receipt_of(obs, expected_subject=expected_subject)
        if r1 != r2: raise Refusal(r1.receipt_id()[:16], code="B0_OWNED_FACT_READBACK_DIFFERS")
        self._live(r2); p = self._p
        state, label = AD.state_for(obs, p["state_policy"]); rid = r2.receipt_id()
        snap = lambda: AD.HealthObservation(obs.kind, copy.deepcopy(obs.facts), obs.source_ref, subject=tuple(obs.subject), scope=obs.scope)      # callbacks get copies: they cannot mutate or detach the receipt-bound fact/subject
        reason, reason_v = p["reason_for"](copy.deepcopy(obs.facts), state); exp = p["expectation_for"](snap()); t = p["times_for"](snap(), r2)
        if not isinstance(t, dict) or set(t) != set(TIME_SLOTS): raise Refusal(",".join(sorted(map(str, t))) if isinstance(t, dict) else "times", code="B0_TIME_PORT_OUTPUT_NOT_THE_TIME_SLOTS")
        key = (p["producer"][0], r2.subject)
        if self._done.get(key, (None,))[0] == rid:                                                          # the same readback-agreed fact is ONE envelope, never a second sequence; the duplicate answer is re-derived from the SINK, not from a cache
            _, eid0, plabel, whole = self._done[key]; got = self._sink.readback(eid0)
            if got is None: raise Refusal(eid0, code="B0_DUPLICATE_ENVELOPE_NOT_IN_SINK")
            if not _same(got, whole): raise Refusal(eid0, code="B0_DUPLICATE_ENVELOPE_NOT_THE_COMMITTED_ENVELOPE")       # the WHOLE retained original envelope (a detached typed copy compared TYPE-EXACTLY), not a field whitelist or a serialization; later profile/clock drift never rewrites it
            return {"label": LABEL, "policy_label": plabel, "envelope": copy.deepcopy(got), "receipt": r2, "committed": "ALREADY_PRODUCED_SAME_RECEIPT", "profile_check": "NOT_RECHECKED_ORIGINAL_ENVELOPE_RETAINED"}
        seq = self._seq.get(key, -1) + 1
        env = {"SOURCE_AUTHORITY_REF": obs.source_ref, "SUBJECT_IDENTITY": {"AUTHORITY_STATE": p["authority_state"], "INSTRUMENT_ID": p["instrument_id"], "SUBJECT": [list(x) for x in r2.subject]}, "SUBJECT_VERSION_OR_HASH": rid,
               "PRODUCER_ID": p["producer"][0], "PRODUCER_VERSION": p["producer"][1], "HEALTH_PROFILE_ID": p["health_profile"][0], "HEALTH_PROFILE_VERSION": p["health_profile"][1], "HEALTH_POLICY_ID": p["health_policy"][0], "HEALTH_POLICY_VERSION": p["health_policy"][1],
               "PRODUCER_REPORTED_LOCAL_STATE": state, "EVIDENCE_REF": rid, "REASON_CODE": reason, "REASON_CODE_VERSION": reason_v, "EXPECTATION_STATE": exp, "CRITICAL_SET_ID": p["critical_set"][0], "CRITICAL_SET_VERSION": p["critical_set"][1],
               "PRODUCER_SEQUENCE": seq, "HEALTH_ENVELOPE_SCHEMA_VERSION": p["schema_version"]}
        env.update(t)
        env["HEALTH_EVENT_ID"] = p["event_id_for"](rid, seq); env["PRODUCER_SIGNATURE_OR_INTEGRITY_BINDING"] = p["integrity_for"](dict(env))
        want = {"SUBJECT_IDENTITY": {"AUTHORITY_STATE": p["authority_state"], "INSTRUMENT_ID": p["instrument_id"], "SUBJECT": [list(x) for x in r2.subject]}, "EVIDENCE_REF": rid, "SUBJECT_VERSION_OR_HASH": rid, "PRODUCER_REPORTED_LOCAL_STATE": state}
        if set(env) != set(PRODUCER_OWNED) or any(env.get(k) != v for k, v in want.items()) or receipt_of(obs, expected_subject=expected_subject) != r2: raise Refusal(rid[:16], code="B0_ENVELOPE_NOT_THE_RECEIPT_BOUND_IDENTITY")      # re-validated BEFORE the sink
        EN.check_envelope(env, p["known_schema_versions"])                                                 # missing/None slot -> HEALTH_ENVELOPE_FIELD_MISSING
        if not EN.exact_json(env): raise Refusal(rid[:16], code="B0_ENVELOPE_NOT_EXACT_JSON_TYPES")        # R57 amendment 2: before any sink effect or state; a tuple/set/subclass from a supplied slot would be serialized into a look-alike
        pc = self._profile_check(env)                                                                          # BEFORE any sink effect
        out = self._commit(copy.deepcopy(env)); self._ar.admit(env, True); self._seq[key] = seq                              # producer-side monotonic sequence is advanced only after the envelope landed
        self._done[key] = (rid, env["HEALTH_EVENT_ID"], label, copy.deepcopy(env))
        return {"label": LABEL, "policy_label": label, "envelope": copy.deepcopy(env), "receipt": r2, "committed": out, "profile_check": pc}          # detached: the caller's copy is not the object that was committed or retained
    def restore_from_index(self, index_reader, expected_history=None):
        """OPT-IN restart restoration of the producer-side state (V3 s C: monotonic ordering within producer/subject scope survives only if the owner's own state does; `_ar`, `_seq` and `_done` are memory-only).
        `index_reader() -> iterable of this producer's COMMITTED envelopes` is SUPPLIED (a real index, its custody and any canonical layout are HELD; none is invented). Each envelope is re-validated (`check_envelope`),
        must be this producer's own, must be reproduced EXACTLY by the SINK's own readback (so a forged or stale index row cannot seed state), and per (producer, subject) must arrive in strictly consecutive sequence from 0
        (reordered / gapped / duplicate -> refuse; nothing is sorted or repaired). All-or-nothing: the live state is swapped only after every row passed; any refusal leaves the producer exactly as it was. Only on a FRESH producer.
        COMPLETENESS (Root187, finding accepted and REPAIRED FOR COVERED CASES): the index alone cannot show that it is the WHOLE history. A TAIL omitted from the index (committed in the sink but not listed) is NOT detected by the per-row checks, and a producer restored from such a prefix can later re-answer an OLD envelope as current (no automatic refusal exists for that case; the earlier statement that it 'would surface later' was FALSE). `expected_history() -> {"n": int>=0, "last": str|None}` is an OPTIONAL SUPPLIED completeness readback held OUTSIDE the index (same shape/semantics as the existing durable-log expected-head readback; n = total committed envelopes of this producer, last = HEALTH_EVENT_ID of the final row in the index order). Supplied: read ONCE before any state swap; missing/raising/malformed -> HELD refusal; fewer rows (incl. an empty known history) -> B0_RESTORE_EXPECTED_HISTORY_MISSING; more -> B0_RESTORE_EXPECTED_HEAD_STALE_OR_ADVANCED; same n other last -> B0_RESTORE_EXPECTED_HEAD_MISMATCH. NOT supplied: the restore still runs but the result says completeness UNVERIFIED_NO_EXPECTED_HISTORY and must not be read as complete recovery. The supplier's own custody is NOT established here; no canonical tip wire is invented."""
        if self._seq or self._done or self._ar._last: raise Refusal("live", code="B0_RESTORE_ONLY_ON_FRESH_PRODUCER")
        self._held()
        if not callable(index_reader): raise Refusal("index", code="B0_RESTORE_INDEX_PORT_INVALID")
        exp = None
        if expected_history is not None:
            try: exp = expected_history()
            except Exception: raise Refusal("expected", code="B0_RESTORE_EXPECTED_HISTORY_HELD")
            if not (type(exp) is dict and set(exp) == {"n", "last"} and type(exp["n"]) is int and exp["n"] >= 0 and (exp["last"] is None or (isinstance(exp["last"], str) and exp["last"])) and ((exp["n"] == 0) == (exp["last"] is None))):
                raise Refusal("expected", code="B0_RESTORE_EXPECTED_HISTORY_HELD")
            exp = dict(exp)
        try: rows = list(index_reader())
        except Exception: raise Refusal("index", code="B0_RESTORE_INDEX_UNREADABLE")
        ar, seqs, done, seen = EN.AntiReplay(), {}, {}, set()
        for raw in rows:
            if not isinstance(raw, dict) or not EN.exact_json(raw): raise Refusal(type(raw).__name__, code="B0_RESTORE_ROW_MALFORMED")      # R57 amendment 2: the row itself must be exact JSON (a tuple/set/subclass anywhere is malformed, not coerced)
            env = copy.deepcopy(raw); EN.check_envelope(env, self._p["known_schema_versions"])
            if env["PRODUCER_ID"] != self._p["producer"][0]: raise Refusal(str(env["PRODUCER_ID"]), code="B0_RESTORE_FOREIGN_PRODUCER")
            eid, sub = env["HEALTH_EVENT_ID"], env["SUBJECT_IDENTITY"].get("SUBJECT")
            if not isinstance(sub, list) or not all(isinstance(x, list) for x in sub): raise Refusal(eid, code="B0_RESTORE_ROW_MALFORMED")
            if eid in seen: raise Refusal(eid, code="B0_RESTORE_DUPLICATE_EVENT")
            seen.add(eid)
            try: got = self._sink.readback(eid)
            except Exception: raise Refusal(eid, code="B0_RESTORE_SINK_UNREADABLE")
            if not _same(got, env): raise Refusal(eid, code="B0_RESTORE_ROW_NOT_THE_SINK_ENVELOPE")
            key = (env["PRODUCER_ID"], tuple(tuple(x) for x in sub)); seq = env["PRODUCER_SEQUENCE"]
            if type(seq) is not int or seq != seqs.get(key, -1) + 1: raise Refusal(eid, code="B0_RESTORE_SEQUENCE_GAP_OR_ORDER")
            ar.admit(env, True); seqs[key] = seq                                    # integrity: the row IS the sink-committed envelope (this producer's own prior output), not a re-verification of its binding
            done[key] = (env["SUBJECT_VERSION_OR_HASH"], eid, "RESTORED_POLICY_LABEL_NOT_RECORDED", copy.deepcopy(env))
        if exp is not None:                                                                     # completeness check BEFORE the state swap
            lastid = rows[-1]["HEALTH_EVENT_ID"] if rows else None
            if len(rows) < exp["n"]: raise Refusal("index", code="B0_RESTORE_EXPECTED_HISTORY_MISSING")
            if len(rows) > exp["n"]: raise Refusal("index", code="B0_RESTORE_EXPECTED_HEAD_STALE_OR_ADVANCED")
            if lastid != exp["last"]: raise Refusal("index", code="B0_RESTORE_EXPECTED_HEAD_MISMATCH")
        self._ar, self._seq, self._done = ar, seqs, done
        return {"restored_subjects": len(seqs), "restored_envelopes": len(rows), "COMPLETENESS": "VERIFIED_AGAINST_SUPPLIED_EXPECTED_HISTORY" if exp is not None else "UNVERIFIED_NO_EXPECTED_HISTORY", "AUTHORITATIVE": False}
    def _profile_check(self, env):
        """The envelope's OWN HEALTH_PROFILE_ID/VERSION must resolve, through the SUPPLIED pinned readback, to a record for exactly that id/version. Missing / foreign / same-id body drift / malformed answer -> refusal BEFORE the sink. No resolver supplied -> labelled unadmitted legacy candidate (never 'qualified')."""
        if self._pr is None: return "PROFILE_UNADMITTED_LEGACY_CANDIDATE"
        i, v = env["HEALTH_PROFILE_ID"], env["HEALTH_PROFILE_VERSION"]
        try: ans = self._pr(copy.deepcopy(env))
        except Refusal as e: raise Refusal(i, code="B0_PROFILE_NOT_PINNED_ADMITTED:" + str(e.code))
        except Exception: raise Refusal(i, code="B0_PROFILE_RESOLVER_RAISED")
        # R66 (Health): bind the answer ONCE as an exact plain (body, digest) pair. A tuple subclass (which can answer differently on each index read) is not an answer; the body is detached and must be exact JSON; every later check (id/version, canonical digest, the independent pin) reads ONLY this one bound pair.
        ok = type(ans) is tuple and len(ans) == 2 and type(ans[0]) is dict and type(ans[1]) is str
        if not ok: raise Refusal(i, code="B0_PROFILE_RESOLVER_ANSWER_NOT_THE_ENVELOPE_PROFILE")
        body, dig = ans[0], ans[1]
        if not (len(dig) == 64 and all(c in "0123456789abcdef" for c in dig) and EN.exact_json(body)): raise Refusal(i, code="B0_PROFILE_RESOLVER_ANSWER_NOT_THE_ENVELOPE_PROFILE")
        body = copy.deepcopy(body)
        bi, bv = body.get("HEALTH_PROFILE_ID"), body.get("HEALTH_PROFILE_VERSION")
        if not (type(bi) is str and type(bv) is str and bi == i and bv == v): raise Refusal(i, code="B0_PROFILE_RESOLVER_ANSWER_NOT_THE_ENVELOPE_PROFILE")
        try: cand = domain_hash(PR_DOMAIN, PR_shape(body))                      # the registry's OWN canonical body/hash rule (no new codec), over the SAME detached body that was id/version-checked
        except Refusal: raise Refusal(i, code="B0_PROFILE_BODY_NOT_CANONICAL_RECORD")
        if type(cand) is not str or cand != dig: raise Refusal(i, code="B0_PROFILE_BODY_DIGEST_MISMATCH")      # body drifted from the pin it is returned with
        pr = self._pr
        own = getattr(pr, "__self__", None) is not None and type(pr.__self__) is HealthProfileRegistry and getattr(pr, "__func__", None) is HealthProfileRegistry.resolve_for_envelope
        if self._pin_of is not None:
            try: want = self._pin_of(i, v)
            except Exception: raise Refusal(i, code="B0_PROFILE_PIN_AUTHORITY_RAISED")
            if type(want) is not str or len(want) != 64: raise Refusal(i, code="B0_PROFILE_PIN_AUTHORITY_ANSWER_MALFORMED")
            if str.__ne__(want, dig): raise Refusal(i, code="B0_PROFILE_NOT_THE_ADMITTED_PIN")      # self-consistent replacement body+digest is not admission
        elif not own: raise Refusal(i, code="B0_PROFILE_PIN_AUTHORITY_NOT_BOUND_HELD")      # arbitrary resolver can supply BOTH body and digest: no admission without a bound pin
        return "PROFILE_PINNED_BODY_VERIFIED"
    def _commit(self, env):
        """`env` is the validated exact-JSON envelope. A typed private reference copy is taken ONCE, BEFORE any sink call, and every comparison below is TYPE-EXACT against it (`_same`): the sink is handed a fresh private copy on each call, so a sink that edits what it was given (before it copies, returns or times out) can neither change the envelope this producer then reports nor make its own edit look like the envelope, and a sink that returns a look-alike (tuple for list, set for list, False for 0) is refused, not coerced."""
        eid = env["HEALTH_EVENT_ID"]; ref = copy.deepcopy(env); handed = lambda: copy.deepcopy(ref)
        pre = self._sink.readback(eid)
        if pre is not None:
            if not _same(pre, ref): raise Refusal(eid, code="B0_SINK_DIFFERENT_PAYLOAD")
            return "ALREADY_COMMITTED"
        try: self._sink.commit(eid, handed())
        except Exception:
            got = self._sink.readback(eid)
            if got is None: raise Refusal(eid, code="B0_SINK_OUTCOME_UNKNOWN")
            if not _same(got, ref): raise Refusal(eid, code="B0_SINK_DIFFERENT_PAYLOAD")
            return "COMMITTED_AFTER_UNKNOWN"
        got = self._sink.readback(eid)
        if not _same(got, ref): raise Refusal(eid, code="B0_SINK_READBACK_NOT_THE_ENVELOPE")
        return "COMMITTED"
