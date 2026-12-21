"""R53 per-ROW typed acceptance bridge (CANDIDATE). Granularity: ONE accepted transition per committed PendingRow (Typed Annex CANONICAL_TRANSITION), distinct from the feature-VERSION
acceptance in tracker/pipeline. Authority stays with the journal: the typed transition is recorded as the body of a journal record in a ROW namespace and becomes accepted only when the
conditional HEAD CAS succeeds (Build Plan E01-M1; here HEAD installs the journal record hash, and the typed transition hash is carried in the body and recomputed by two encoders).
SUPPLIED, never defaulted: attempt-time port (coordination/attempt_time; a fresh time per CAS attempt; AVAILABLE_ASOF == CANONICAL_ACCEPTED_AT), commit-point id port (derivation rule is
not defined by any source read: unbound = HELD), the verification-evidence ref, currentness state and status event symbols (checked against the supplied code tables).
GATED rows (R56; Parent p236-243, Typed Annex p357-358/p415-416 'GATE_DEPENDENCY_TRANSITION_REF required IFF gated'): a gated row REQUIRES a gate_dependency_transition_ref, an ungated row must not carry one, and a gated acceptance also REQUIRES an OPTIONAL SUPPLIED relation port `gate_dependency_relation(ref, row) -> True` that vouches the ref names an ACCEPTED transition standing in the source-owned relation to the row's GATE_DEPENDENCY_HASH (no source read defines that equality, so no hash/ref-target equality is invented here); missing port = HELD; false/non-True/raising/malformed = refused. All before any time mint or append. NOT claimed: qualified clock, normative commit-point id, byte admission (D13), gate/hold clearance. Legacy feature-VERSION journals and probe path are untouched."""
import copy, hashlib, json
from ..errors import Refusal, UnknownCommit, IntegrityFailure, StaleFence
from ..coordination import attempt_time as AT
from tracker_component.journal_port import HeadMismatch
from tracker_component.canonical import canonical_json
from ..schema import objects as O, independent as X
from ..schema.encoding import Ref
from .materialization.row_store import _xref, _ref_j, independent_dict
from .verification.verification_result import issued_by_verifier_run, PASS
from .verification.row_step_verifier import SCOPE_ROW_STEP

KIND = "ROW_ACCEPTED"
VERSION_TAG = "ROW_TRANSITION_CANDIDATE_V1"

def row_namespace(row):
    return "rowtx/%s/%s/%s/%s" % (row.feature_id.hex(), row.instrument_id.hex(), row.timeframe_id.hex(), row.materialization_version.encode("utf-8").hex())

def transition_independent_dict(t, c):
    return {"row_content_hash": c.row_content_hash, "verification_evidence_ref": _xref(t, c.verification_evidence_ref), "sifp_fencing_epoch": c.sifp_fencing_epoch,
            "canonical_commit_point_id": c.canonical_commit_point_id, "canonical_accepted_at": c.canonical_accepted_at, "available_asof": c.available_asof,
            "gate_dependency_transition_ref": None if c.gate_dependency_transition_ref is None else _xref(t, c.gate_dependency_transition_ref),
            "currentness_state_at_acceptance": t.enums["CURRENTNESS_STATE"][c.currentness_state_at_acceptance], "status_event": t.enums["TRANSITION_STATUS_EVENT"][c.status_event]}

def failed_input_verdict(port, row, row_hash, status=None):
    """Parent V1.2 s1 (p29): a rejected/failed speculative input invalidates ONLY directly dependent staged work PROVEN BY LINEAGE. Through an OPTIONAL SUPPLIED exact lineage readback `port(row) -> False | True | None` (False = no failed speculative input is a direct source of this staged row; True = one is; None = unreadable) a GATED row that directly depends on a failed input is stopped before acceptance/publication. Absent port = legacy (unchanged); None = HELD; True = refused; any other result/raise = refused. Immutable rows/history are not touched; no invalidation record/status/carrier is invented; the port decides the (source-owned) lineage and nothing recursive is followed here."""
    if port is None: return
    try: v = port(row)
    except Exception: raise Refusal(row_hash, code="GATED_ROW_FAILED_INPUT_PORT_RAISED")
    if v is None: raise Refusal(row_hash, code="GATED_ROW_FAILED_INPUT_LINEAGE_HELD")
    if v is True:
        if status is not None: status.record(row, row_hash)                                                  # OPTIONAL non-authoritative candidate-status evidence (Annex p361-370); the stop itself never depends on it succeeding silently
        raise Refusal(row_hash, code="GATED_ROW_DEPENDS_ON_FAILED_SPECULATIVE_INPUT")
    if v is not False: raise Refusal(row_hash, code="GATED_ROW_FAILED_INPUT_RESULT_MALFORMED")


class RowAcceptor:
    def __init__(self, journals, rows, tables, time_port, commit_point_port, gate_dependency_relation=None, failed_input_check=None, failed_input_status=None):
        AT.port_ok(time_port)
        if commit_point_port is None: raise Refusal("commit-point id port", code="COMMIT_POINT_RULE_NOT_SUPPLIED_HELD")
        if not callable(getattr(commit_point_port, "derive", None)): raise Refusal("commit-point id port", code="COMMIT_POINT_PORT_INVALID")
        if failed_input_check is not None and not callable(failed_input_check): raise Refusal("failed input port", code="FAILED_INPUT_CHECK_PORT_INVALID")
        self._failed = failed_input_check; self._fstat = failed_input_status
        if gate_dependency_relation is not None and not callable(gate_dependency_relation): raise Refusal("gate dependency relation port", code="GATE_DEPENDENCY_RELATION_PORT_INVALID")
        self._j, self._rows, self._t, self._time, self._cp = journals, rows, copy.deepcopy(tables), time_port, commit_point_port; self._gate_rel = gate_dependency_relation
        if getattr(time_port, "ATOMIC_TXN", False) is True:      # R122 (S1): an atomic source lives in the SAME store as the journals it stamps; it is bound here (never to a separate marker or counter store)
            st = getattr(journals, "_store", getattr(journals, "_s", None))
            if st is None: raise Refusal("journals", code="ATOMIC_TIME_SOURCE_NEEDS_THE_JOURNAL_STORE_HELD")
            if getattr(time_port, "_s", None) is None: self._time = time_port.bind(st)
            elif time_port._s is not st: raise Refusal("store", code="ATOMIC_TIME_SOURCE_NOT_IN_THE_JOURNAL_STORE_HELD")

    @staticmethod
    def _accepted_rows(records):
        out = {}
        for r in records:
            if r.kind != KIND: raise Refusal(r.kind, code="ROW_NAMESPACE_FOREIGN_KIND")
            b = json.loads(r.body_json); out[b["row_content_hash"]] = r
        return out

    @staticmethod
    def _journal_high_water(acc):
        ts = [AT.accepted_time_of(r) for r in acc.values()]; ts = [t for t in ts if t is not None]
        return max(ts) if ts else None
    def check_time_continuity(self, row_hashes):
        """R116 (item 10): at a reopen, the accepted high-water of the reopened chain is handed to the time source as an independent floor BEFORE any acceptance (a source that is behind the chain is held)"""
        hw = None
        for h in row_hashes:
            ns = row_namespace(self._rows.load(h)); st = getattr(self._j, "_store", None)
            if st is not None:      # READ-ONLY: a journal handle that never acquires the epoch (an open may not write or bump any head)
                from ..coordination.object_store_journal import ObjectStoreJournal
                j = ObjectStoreJournal(st, ns, "r116-continuity-reader")
            else: j = self._j.journal(ns)
            top = self._journal_high_water(self._accepted_rows(j.read_from(1)))
            if top is not None and (hw is None or top > hw): hw = top
        f = getattr(self._time, "assert_floor", None)
        if f is not None: f(hw)
        return hw
    def _bind_stored_row(self, row_hash, res, row):
        """R74: the verification result must describe the ACTUAL stored row, not merely carry its hash. The loaded row's content hash is recomputed here by the independent encoder, and the result subject's state tuple digest, predecessor hash, projection bits and step index must equal what the loaded row holds (exact types). A result produced for another row object (a different state under a hash a misconfigured recompute port echoed) is refused before any time mint or append."""
        try: ih = X.row_hash(independent_dict(self._t, row), self._t.enums).hex()
        except Exception: raise Refusal(row_hash, code="ROW_STORED_HASH_NOT_RECOMPUTABLE")
        if type(ih) is not str or ih != row_hash: raise Refusal(row_hash, code="ROW_STORED_HASH_DIFFERS_FROM_RECOMPUTED")
        sub = dict(res.subject); st = row.state_tuple
        if type(st) is not bytes or sub.get("state_tuple_sha256") != hashlib.sha256(st).hexdigest(): raise Refusal(row_hash, code="ROW_VERIFICATION_STATE_NOT_THE_STORED_STATE")
        pr = row.predecessor_row_hash
        if sub.get("predecessor_row_hash") != ("" if pr is None else pr.hex()): raise Refusal(row_hash, code="ROW_VERIFICATION_PREDECESSOR_NOT_THE_STORED_PREDECESSOR")
        pb = row.published_projection_bits
        if sub.get("published_projection_bits") != (pb.hex() if type(pb) is bytes else None) or sub.get("step_index") != (str(row.step_index) if type(row.step_index) is int else None): raise Refusal(row_hash, code="ROW_VERIFICATION_PROJECTION_OR_STEP_NOT_THE_STORED_ROW")

    @staticmethod
    def _bind_evidence(row_hash, res, ref):
        """The accepted transition is bound to the ACTUAL independent row-step verification of THIS row: a typed PASS of scope ROW_STEP issued by an actual verifier run (in-process receipt, not a security boundary) whose subject names this row, and an
        evidence ref whose hash IS that result's hash. A byte-hash match alone, another row's result, another scope, or a ref not naming the result is refused."""
        if not issued_by_verifier_run(res): raise Refusal("verification result", code="ROW_VERIFICATION_NOT_ISSUED_BY_A_VERIFIER_RUN")
        res.require_pass(SCOPE_ROW_STEP)
        if res.status != PASS or dict(res.subject).get("row_content_hash") != row_hash: raise Refusal(row_hash, code="ROW_VERIFICATION_NOT_FOR_THIS_ROW")
        if ref is None or ref.target_hash != bytes.fromhex(res.result_hash): raise Refusal("evidence ref", code="EVIDENCE_REF_DOES_NOT_NAME_THE_VERIFICATION")
        sub = dict(res.subject)                                                  # belt-and-braces over the verifier's own PASS: the stages that bind the schema/program identity must be on the result
        if sub.get("schema_identity") != "REGISTRY_BOUND": raise Refusal(row_hash, code="ROW_SCHEMA_IDENTITY_NOT_REGISTRY_BOUND")
        if sub.get("invariants") not in ("EVALUATED_PASS", "NONE_DECLARED"): raise Refusal(row_hash, code="ROW_INVARIANTS_NOT_EVALUATED")

    def _check_gate(self, row, row_hash, ref):
        """Typed Annex p415-416: the transition ref is required IFF the row is gated. Runs BEFORE any time mint/append; a supplied relation port decides the (source-owned, unspecified) ref<->GATE_DEPENDENCY_HASH relation."""
        gated = row.speculation_mode == "GATED_ONE_STEP"
        if not gated:
            if ref is not None: raise Refusal(row_hash, code="GATE_DEPENDENCY_TRANSITION_REF_NOT_ALLOWED_FOR_UNGATED_ROW")
            return
        if ref is None: raise Refusal(row_hash, code="GATE_DEPENDENCY_TRANSITION_REF_REQUIRED_FOR_GATED_ROW")
        if type(ref) is not Ref: raise Refusal(row_hash, code="GATE_DEPENDENCY_TRANSITION_REF_MALFORMED")
        if not isinstance(ref.target_id, bytes) or not ref.target_id or not isinstance(ref.target_hash, bytes) or len(ref.target_hash) != 32: raise Refusal(row_hash, code="GATE_DEPENDENCY_TRANSITION_REF_MALFORMED")
        if self._gate_rel is None: raise Refusal(row_hash, code="GATE_DEPENDENCY_RELATION_NOT_SUPPLIED_HELD")
        try: ok = self._gate_rel(ref, row)
        except Exception: raise Refusal(row_hash, code="GATE_DEPENDENCY_RELATION_PORT_RAISED")
        if ok is not True: raise Refusal(row_hash, code="GATE_DEPENDENCY_RELATION_NOT_VERIFIED")
        failed_input_verdict(self._failed, row, row_hash, self._fstat)

    def accept(self, row_hash, *, verification_result, verification_evidence_ref, currentness_state, status_event, gate_dependency_transition_ref=None):
        row = self._rows.load(row_hash)                                         # committed, re-verified row only
        atomic = getattr(self._time, "ATOMIC_TXN", False) is True
        if getattr(type(self._time), "SIM_DURABLE", False) is True:
            vf = getattr(self._time, "verify", None)
            if not callable(vf): raise Refusal(row_hash, code="ATTEMPT_TIME_SOURCE_VERIFY_NOT_AVAILABLE_HELD")      # fail closed: a source that declares itself durable but cannot be re-proven is never trusted
            if not atomic and not AT.legacy_scope_active(getattr(self._time, "legacy_scope", None)): raise Refusal(row_hash, code="STRICT_ROW_ACCEPTANCE_REQUIRES_THE_ATOMIC_TIME_PROOF_HELD")      # R122: a durable source whose marker and counter are NOT committed with the journal head cannot authorise a strict acceptance (only inside the explicit legacy scope)
            vf()      # R118 (item 1): the durable source is re-proven BEFORE any effect, even when no mint follows
        self._bind_evidence(row_hash, verification_result, verification_evidence_ref); self._bind_stored_row(row_hash, verification_result, row)      # both before ANY time mint, append or child effect
        j = self._j.journal(row_namespace(row)); seen = set()
        for _ in range(3):
            if not j.epoch_is_current(): raise StaleFence("fence lost before row acceptance")
            basis = j.head(); acc = self._accepted_rows([r for r in j.read_from(1) if r.seq <= basis.seq])
            if row_hash in acc and atomic:
                try: self._time.verify()      # R123: an accepted record is RETURNED (credited) only after the source passes its own continuity proof; the accepted history itself is never touched
                except Refusal as e: raise Refusal(row_hash, code="ATTEMPT_TIME_SOURCE_DAMAGED_AFTER_THE_ACCEPTANCE_HELD:" + str(e.code)[:90]) from e
            if row_hash in acc:                                                  # idempotent replay: the SAME record, no new time - but ONLY for the SAME request; a retry naming a different evidence ref / currentness / status event / gate ref is refused, never answered with a record that does not reflect it
                b = json.loads(acc[row_hash].body_json)
                if (b["verification_evidence_ref"], b["currentness_state_at_acceptance"], b["status_event"], b["gate_dependency_transition_ref"]) != (_ref_j(verification_evidence_ref), currentness_state, status_event, _ref_j(gate_dependency_transition_ref)): raise Refusal(row_hash, code="ROW_ACCEPTANCE_REPLAY_DIFFERS_FROM_RECORD")
                return acc[row_hash]
            self._check_gate(row, row_hash, gate_dependency_transition_ref)
            if row.predecessor_row_hash is not None and row.predecessor_row_hash.hex() not in acc: raise Refusal(row_hash, code="PREDECESSOR_ROW_NOT_ACCEPTED")
            cp = self._cp.derive(row_hash)
            if type(cp) is not bytes or len(cp) != 16: raise Refusal("commit-point id", code="COMMIT_POINT_ID_INVALID")
            if atomic: t, tproof = self._time.begin(seen)      # R122: a candidate for THIS attempt, derived from the current proof generation; it is authorised only if the one commit below wins
            else: t = AT.mint_fresh(self._time, seen)
            hw = self._journal_high_water(acc)      # R116 (item 10): an independent proof from the AUTHORITATIVE chain: a minted time must lie strictly after every time already accepted in this row's journal
            if hw is not None and t <= hw and getattr(type(self._time), "SIM_DURABLE", False) is True: raise Refusal("%r <= %r" % (t, hw), code="ATTEMPT_TIME_NOT_AFTER_THE_CHAIN_HIGH_WATER_HELD")
            c = O.CanonicalTransition(bytes.fromhex(row_hash), verification_evidence_ref, j.epoch, cp, t, t, gate_dependency_transition_ref, currentness_state, status_event)
            th = O.transition_hash(self._t, c)
            if X.transition_hash(transition_independent_dict(self._t, c), self._t.enums) != th: raise IntegrityFailure("independent transition hash disagrees with producer")
            body = {"version": VERSION_TAG, "row_content_hash": row_hash, "transition_hash": th.hex(), "verification_evidence_ref": _ref_j(verification_evidence_ref),
                    "sifp_fencing_epoch": j.epoch, "canonical_commit_point_id": cp.hex(), AT.TIME_KEY: t, "available_asof": t,
                    "gate_dependency_transition_ref": _ref_j(gate_dependency_transition_ref), "currentness_state_at_acceptance": currentness_state, "status_event": status_event}
            if not j.epoch_is_current(): raise StaleFence("fence lost before row acceptance commit")
            if getattr(type(self._time), "SIM_DURABLE", False) is True and not atomic: self._time.verify()      # R119 (item 1): the durable source is re-proven immediately before the commit, AFTER the mint: a marker or binding damaged since the mint refuses here (the mint stays spent, nothing is accepted, nothing is re-minted)
            if atomic:
                seen.add(t)      # R123: the candidate is BURNED for this call whatever happens to the commit: the next attempt is strictly later (fresh time, hash and key), never a byte-identical rewrite
                try: rec, _how = j.append_atomic(basis, KIND, body, tproof)
                except HeadMismatch: continue      # a failed compare wrote nothing; the next attempt re-reads the chain and the proof generation (a fresh attempt)
                except Refusal as e:
                    if e.code == "TIME_PROOF_GENERATION_MOVED_RETRY": continue
                    raise
                except UnknownCommit: continue      # the chain is read back at the top of the loop: an acceptance that landed (even under a later winner) is returned as the SAME record, never reissued
                try: self._time.verify()      # R123: the source is re-proven BEFORE the record is returned/credited (a commit followed by damage and an unknown acknowledgement is not credited; the landed record stays in the chain)
                except Refusal as e: raise Refusal(row_hash, code="ATTEMPT_TIME_SOURCE_DAMAGED_AFTER_THE_ACCEPTANCE_HELD:" + str(e.code)[:90]) from e
                return rec
            try:
                rec = j.append(basis, KIND, body)
            except HeadMismatch:
                continue
            except UnknownCommit:
                rec = AT.find_attempt(j, basis, KIND, canonical_json(body))
                if rec is None: continue
            if getattr(type(self._time), "SIM_DURABLE", False) is True:      # R120 (items 1/4): the proof is repeated AFTER the conditional publication (and after an UnknownCommit resolved to our own record). It does NOT make the publication atomic with the proof (the marker and the journal head live in different stores: NAMED LIMIT): it only stops THIS path from reporting an acceptance whose source was damaged inside the CAS window
                try: self._time.verify()
                except Refusal as e: raise Refusal(row_hash, code="ATTEMPT_TIME_SOURCE_DAMAGED_INSIDE_THE_COMMIT_WINDOW_HELD:" + str(e.code)[:90]) from e
            return rec
        raise Refusal(row_hash, code="ROW_ACCEPTANCE_RACE_EXHAUSTED")
