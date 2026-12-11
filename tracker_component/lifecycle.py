"""R7 lifecycle semantics on the ONE owning journal HEAD. SOURCE STATUS (R49 correction; Matrix 1RRZD4i_81Q4L6koxqyNs4INELOuI8aKVupznM-aBmTc head, "R7 SOURCE-SELECTION CHANGE SET 01", read in full for this
status): the exact 33,636 B R7 (Drive 17s4MY6_..., sha256 464724759119a752...ba282) is selected as CURRENT CONDITIONAL DESIGN SOURCE, sections 1-6 only, for the isolated Stage A replica; sections 7-9 fences remain;
within those named intersections it controls Composer Binding V1, outside them V1 controls; the immutable body's dated NOT ADOPTED wrapper is historical at that scoped selection. THIS RUNTIME CODE REMAINS CANDIDATE/UNQUALIFIED:
a design-source selection is not operational reliance. No principal, grant authority, trust anchor, clock domain, provider or deadline is appointed or proven: grant ids are OPAQUE strings and a revocation is a journal fact,
not a security control. Implemented (R7 section -> method):
  s3 R5 terminal rule      revoke_grant + derived refusal in _verify_order (issuer/builder grant revocation REVOKES every nonterminal affected order, claim ABANDONED, no same-order revival;
                           accepted/consumed history immutable; verifier/intake/acceptance-origin grant revocation only refuses NEW dispositions, no order consequence).
  s3 creation lineage      replace_creation (terminal unsuccessful lineage never relabelled/reused; new creation id + explicit parent link; fresh lookup gate; consumed lineage => reuse, never recreate).
  s4 RD4a                  admit_attempt / reject_attempt (distinct BUILDER_BUILD_ID, bound to order/claim/creation/builder grant/reservation generation/correction parent).
  s5 RD4b                  record_review / dispose (REVIEW_REQUIRED nonterminal, immutable old report, one current disposition, final accept/reuse unique, no revival).
s6 strict A: only the GENERIC fail-closed lease interface exists here (`lease_admit_attempt` with an injected time-aware commit port; no port => the lease effect refuses). NOT implemented: the real atomic time-aware primitive, the approved clock domain/config and any duration (Branch B is never a fallback; no private counter or pre-CAS clock check); staged-report NON-ALLOCATION is by construction
(nothing here allocates FEATURE_ID/FEATURE_VERSION/REGISTRY_ENTRY_REF and a report has no visibility before its REPORT_DISPOSITION record); wiring to the real principals/grants.
This module changes no governance state; a merge or test pass clears no gate."""
import copy
from .journal_port import HeadMismatch
from .claims import ClaimService, Refusal, FINAL, _recorded
from .order import (CLAIM_ABANDONED, GRANT_REVOKED, ATTEMPT_ADMITTED, ATTEMPT_REJECTED, LINEAGE_REPLACED, REVIEW_DECIDED, REPORT_DISPOSITION, ORDER_REVOKED)
from .lookup_adapter import construction_gate, INCOMPLETE_LOOKUP, DUPLICATE_OR_NEAR

ISSUER, BUILDER = "issuer", "builder"
NO_ORDER_CONSEQUENCE = frozenset({"verifier", "intake", "acceptance-origin"})
GRANT_ROLES = frozenset({ISSUER, BUILDER}) | NO_ORDER_CONSEQUENCE
VERDICTS = FINAL | {"REVIEW_REQUIRED"}


class ReplicaLifecycle(ClaimService):
    def _need_grant(self, gid):
        if not isinstance(gid, str) or not gid:
            raise Refusal("GRANT_ID_REQUIRED")
        if gid in self._p.grants_revoked:
            raise Refusal("GRANT_REVOKED", gid)

    # -- s3 R5 -------------------------------------------------------------------------------------------------------
    @_recorded("REVOKE_GRANT")
    def revoke_grant(self, grant_id: str, role: str):
        if role not in GRANT_ROLES:
            raise Refusal("GRANT_ROLE_UNKNOWN", role)
        def build(head):
            prior = self._p.grant_roles.get(grant_id)
            if prior is not None and prior != role:
                raise Refusal("GRANT_ROLE_CONFLICT", grant_id)
            if grant_id in self._p.grants_revoked:
                return None, None                               # exact replay
            return GRANT_REVOKED, {"grant_id": grant_id, "role": role}
        self._commit(build)
        return self.settle()

    @_recorded("SETTLE")
    def settle(self):
        """Reconcile OUTSTANDING consequences of issuer/builder grant revocation after any partial phase (idempotent, restart-safe, race-safe): revoke a still-live affected order AND abandon every
        still-BOUND claim of every grant-affected order, including orders already revoked by an earlier partial run. Consumed (accepted) history is never touched. EVERY append is decided by a builder
        that re-reads current state at the pinned basis on each retry (R50), so a concurrent settle can never produce a second revocation/abandonment. Authority never depends on this having run."""
        self._p.sync(self._j)
        done = []
        for oid in list(self._p.orders):
            acted = []
            def revoke(head, oid=oid):
                raw = self._p.orders[oid]
                if oid in self._p.revoked or self._order_audit_only(oid) or self._order_closed(oid) or not self._order_grant_revoked(oid, raw["issued_by"]):
                    return None, None
                acted.append(1); return ORDER_REVOKED, {"order_id": oid, "reason": "GRANT_REVOCATION"}
            self._commit(revoke)
            for cid in [c["claim_id"] for c in self._p.claims.values() if c["order_id"] == oid]:
                def abandon(head, cid=cid, oid=oid):
                    c = self._p.claims[cid]
                    if c["state"] != "BOUND" or self._order_audit_only(oid) or not self._order_grant_revoked(oid, self._p.orders[oid]["issued_by"]):
                        return None, None
                    acted.append(1); return CLAIM_ABANDONED, {"claim_id": cid, "reason": "GRANT_REVOCATION"}
                self._commit(abandon)
            if acted: done.append(oid)
        return done

    @_recorded("REPLACE_CREATION")
    def replace_creation(self, *, old_creation_id: str, new_creation_id: str, subject_key: str, order_id: str, lookup_outcome):
        gate = construction_gate(lookup_outcome)
        if gate == INCOMPLETE_LOOKUP:
            raise Refusal("INCOMPLETE_LOOKUP")
        if gate == DUPLICATE_OR_NEAR:
            raise Refusal("DUPLICATE_OR_NEAR_REUSE_CANONICAL_IDENTITY")
        def build(head):
            old = self._p.request_claim.get(old_creation_id)
            if old is None:
                raise Refusal("OLD_CREATION_UNKNOWN", old_creation_id)
            st = self._p.claims[old]["state"]
            old_order = self._p.claims[old]["order_id"]
            if st == "CONSUMED" or self._order_final(old_order):
                raise Refusal("OLD_LINEAGE_SUCCEEDED_REUSE_NOT_RECREATE", old_creation_id)      # an accepted/reused order is a successful lineage whatever the claim row says (R7 s3: reuse, never recreate)
            if st == "BOUND" and old_order not in self._p.revoked and not self._order_grant_revoked(old_order, self._p.orders[old_order]["issued_by"]):
                raise Refusal("OLD_LINEAGE_NOT_TERMINAL", old_creation_id)
            if self._p.lineage_parent.get(new_creation_id) == old_creation_id:
                return None, None                                               # exact replay / resume after a partial commit (the link is already durable)
            if new_creation_id in self._p.request_claim or new_creation_id in self._p.lineage_parent:
                raise Refusal("CREATION_ID_REUSED", new_creation_id)
            if order_id == old_order:
                raise Refusal("REPLACEMENT_NEEDS_NEW_ORDER", order_id)       # no same-order revalidation/resumption
            self._verify_order(order_id, subject_key, head.seq)
            return LINEAGE_REPLACED, {"new_creation_id": new_creation_id, "parent_creation_id": old_creation_id}
        self._commit(build)
        return self.reserve(subject_key=subject_key, request_id=new_creation_id, order_id=order_id, lookup_outcome=lookup_outcome)

    def _verify_order_now(self, order_id, subject_key):
        return self._verify_order(order_id, subject_key, self._basis().seq)

    def parent_of(self, creation_id):
        self._p.sync(self._j)
        return self._p.lineage_parent.get(creation_id)

    # -- s4 RD4a -----------------------------------------------------------------------------------------------------
    def _admit_build(self, binding, head, deadline_ref=None):
        """The ONE guarded admission path (R50): ordinary and lease admission both validate here; lease adds only the deadline binding."""
        build_id, order_id, claim_id = binding["build_id"], binding["order_id"], binding["claim_id"]
        if not isinstance(build_id, str) or not build_id:
            raise Refusal("BUILD_ID_REQUIRED")
        creation_request_id, builder_grant, correction_parent = binding["creation_request_id"], binding["builder_grant"], binding["correction_parent"]
        self._need_grant(builder_grant)
        self._verify_order(order_id, None, head.seq)
        c = self._p.claims.get(claim_id)
        if c is None or c["order_id"] != order_id or c["request_id"] != creation_request_id:
            raise Refusal("ATTEMPT_BINDING_MISMATCH")      # CREATION_REQUEST_ID == claim request id is a CANDIDATE reading
        if c["state"] != "BOUND":
            raise Refusal("CLAIM_NOT_BOUND", c["state"])
        prev = self._p.attempts.get(build_id)
        if prev is not None:
            if {k: prev[k] for k in binding if k != "correction_parent"} != {k: v for k, v in binding.items() if k != "correction_parent"} or prev["correction_parent"] != correction_parent:
                raise Refusal("BUILD_ID_CONFLICT", build_id)
            if prev.get("deadline_ref") != deadline_ref:
                raise Refusal("BUILD_ID_CONFLICT", build_id)       # a leased attempt replays only through the lease path with the SAME deadline_ref, and vice versa
            return None, None                               # exact replay returns existing
        if self._order_final(order_id):
            raise Refusal("ORDER_TERMINAL_FINAL_DISPOSITION", order_id)      # R7 s5: audit-only once ACCEPTED/REUSED (a NEW attempt only; exact replay above stays idempotent)
        mine = sorted((a for a in self._p.attempts.values() if a["order_id"] == order_id), key=lambda a: a["seq"])
        if any(a["state"] == "ADMITTED" for a in mine):
            raise Refusal("ATTEMPT_ALREADY_LIVE")
        if mine and correction_parent != mine[-1]["build_id"]:
            raise Refusal("CORRECTION_PARENT_REQUIRED")
        if not mine and correction_parent is not None:
            raise Refusal("CORRECTION_PARENT_UNKNOWN")
        body = dict(binding, reservation_generation=len(mine) + 1)
        if deadline_ref is not None:
            body["deadline_ref"] = copy.deepcopy(deadline_ref)
        return ATTEMPT_ADMITTED, body

    @_recorded("ADMIT_ATTEMPT")
    def admit_attempt(self, *, build_id, order_id, claim_id, creation_request_id, builder_grant, correction_parent=None):
        """NOT a lease effect: it carries no deadline. Lease-dependent admission is `lease_admit_attempt` (fail-closed without a qualified time-aware port)."""
        binding = {"build_id": build_id, "order_id": order_id, "claim_id": claim_id, "creation_request_id": creation_request_id,
                   "builder_grant": builder_grant, "correction_parent": correction_parent}
        self._commit(lambda head: self._admit_build(binding, head))
        return copy.deepcopy(self._p.attempts[build_id])

    @_recorded("REJECT_ATTEMPT")
    def reject_attempt(self, build_id, reason):
        def build(head):
            a = self._p.attempts.get(build_id)
            if a is None or a["state"] != "ADMITTED":
                raise Refusal("ATTEMPT_NOT_ADMITTED", build_id)
            if self._order_final(a["order_id"]):
                raise Refusal("ORDER_TERMINAL_FINAL_DISPOSITION", a["order_id"])      # a final effect cannot be turned into a rejected attempt
            c = self._p.claims.get(a["claim_id"])
            if c is None or c["state"] != "BOUND":
                raise Refusal("CLAIM_NOT_BOUND", None if c is None else c["state"])      # R7 s3/s5: a fenced reservation on a terminal order is audit-only, not rewritable
            self._verify_order(a["order_id"], None, head.seq)
            return ATTEMPT_REJECTED, {"build_id": build_id, "reason": reason}
        self._commit(build)
        return copy.deepcopy(self._p.attempts[build_id])

    def attempt(self, build_id):
        self._p.sync(self._j)
        a = self._p.attempts.get(build_id)
        if a is None:
            return None
        return copy.deepcopy(a)

    def attempt_effective_state(self, build_id):
        """Fail-closed readback of an attempt: ADMITTED only while the reservation is live; FENCED once its order/claim is terminal, revoked or ineligible; REJECTED as journaled; None if unknown. `attempt()` keeps the journaled history row unchanged."""
        self._p.sync(self._j)
        a = self._p.attempts.get(build_id)
        return None if a is None else self._effective_attempt_state(a)

    def _effective_attempt_state(self, a):
        """R7 s3: reservations of a revoked/closed/terminal order are FENCED. The journaled `state` is history; a consumer must read `effective_state`, which fails closed (anything but a live ADMITTED reads FENCED or REJECTED)."""
        if a["state"] != "ADMITTED":
            return a["state"]
        c = self._p.claims.get(a["claim_id"])
        if c is None or c["state"] != "BOUND" or self._order_final(a["order_id"]):
            return "FENCED"
        try:
            self._verify_order(a["order_id"], None, self._basis().seq)
        except Refusal:
            return "FENCED"
        return "ADMITTED"

    # -- s5 RD4b -----------------------------------------------------------------------------------------------------
    def _final(self, package_id):
        return next((d for d in self._p.dispositions.get(package_id, []) if d["verdict"] in FINAL), None)

    @staticmethod
    def _check_package_relation(a, order_id, claim_id, creation_request_id):
        """R7 s4: the package carries its own order/claim/creation references; Tracker verifies every relation against the admitted attempt. Mismatch cannot yield an effect."""
        if (order_id, claim_id, creation_request_id) != (a["order_id"], a["claim_id"], a["creation_request_id"]):
            raise Refusal("ATTEMPT_BINDING_MISMATCH", a["build_id"])

    @_recorded("RECORD_REVIEW")
    def record_review(self, *, package_id, package_hash, prior_report_hash, build_id, order_id, claim_id, creation_request_id, expected_review_generation, decision, origin_grant, decision_evidence_hash):
        def build(head):
            self._need_grant(origin_grant)
            a = self._p.attempts.get(build_id)
            if a is None or a["state"] != "ADMITTED":
                raise Refusal("ATTEMPT_NOT_ADMITTED", build_id)
            self._check_package_relation(a, order_id, claim_id, creation_request_id)
            self._verify_order(a["order_id"], None, head.seq)
            if self._final(package_id):
                raise Refusal("FINAL_DISPOSITION_EXISTS")
            c = self._p.claims.get(a["claim_id"])
            if c is None or c["state"] != "BOUND":
                raise Refusal("CLAIM_NOT_BOUND", None if c is None else c["state"])      # R7 s5: review resolution cannot revive an ineligible (released/abandoned/consumed) state
            if self._order_final(a["order_id"]):
                raise Refusal("ORDER_TERMINAL_FINAL_DISPOSITION", a["order_id"])      # a review of any package of an audit-only order writes nothing
            ds = self._p.dispositions.get(package_id, [])
            if ds and ds[0]["build_id"] != build_id:
                raise Refusal("PACKAGE_OWNED_BY_ANOTHER_ATTEMPT", package_id)      # the review must come from the SAME owning order/claim/creation/attempt/reservation generation
            if not ds or ds[-1]["report_hash"] != prior_report_hash or ds[-1]["verdict"] != "REVIEW_REQUIRED" or ds[-1]["package_hash"] != package_hash:
                raise Refusal("REVIEW_NOT_AGAINST_CURRENT_REVIEW_REQUIRED_REPORT")
            have = sum(1 for k in self._p.reviews if k[0] == package_id)
            if type(expected_review_generation) is not int or expected_review_generation != have:      # R56 D10: bool/float must not satisfy the optimistic-concurrency generation
                raise Refusal("REVIEW_GENERATION_MISMATCH")
            if (package_id, prior_report_hash) in self._p.reviews:
                return None, None
            return REVIEW_DECIDED, {"package_id": package_id, "package_hash": package_hash, "prior_report_hash": prior_report_hash, "build_id": build_id,
                                    "decision": decision, "origin_grant": origin_grant, "decision_evidence_hash": decision_evidence_hash,
                                    "review_generation": have + 1}
        self._commit(build)
        return copy.deepcopy(self._p.reviews[(package_id, prior_report_hash)])

    @_recorded("DISPOSE")
    def dispose(self, *, package_id, package_hash, report_id, report_hash, verdict, build_id, order_id, claim_id, creation_request_id, origin_grant, prior_report_hash=None):
        if verdict not in VERDICTS:
            raise Refusal("VERDICT_NOT_ADMITTED_HERE", str(verdict))     # REJECT is an attempt rejection (reject_attempt), not a package disposition
        def build(head):
            self._need_grant(origin_grant)
            a = self._p.attempts.get(build_id)
            if a is None or a["state"] != "ADMITTED":
                raise Refusal("ATTEMPT_NOT_ADMITTED", build_id)
            self._check_package_relation(a, order_id, claim_id, creation_request_id)
            self._verify_order(a["order_id"], None, head.seq)
            c = self._p.claims.get(a["claim_id"])
            if c is None or c["state"] != "BOUND":
                raise Refusal("CLAIM_NOT_BOUND")
            for pid, dd in self._p.dispositions.items():
                if pid != package_id and any(d["report_id"] == report_id for d in dd):
                    raise Refusal("REPORT_ID_REBOUND_TO_DIFFERENT_BYTES", report_id)      # R7 s2/s5: a report identity is bound once, across packages too
                if pid != package_id and any(d["report_hash"] == report_hash for d in dd):
                    raise Refusal("REPORT_HASH_REUSED", report_hash)
            ds = self._p.dispositions.get(package_id, [])
            if ds and ds[0]["build_id"] != build_id:
                raise Refusal("PACKAGE_OWNED_BY_ANOTHER_ATTEMPT", package_id)
            same = next((d for d in ds if d["report_id"] == report_id), None)
            if same is not None:
                if same["report_hash"] != report_hash or same["verdict"] != verdict or same["package_hash"] != package_hash:
                    raise Refusal("REPORT_ID_REBOUND_TO_DIFFERENT_BYTES")
                return None, None                                       # exact replay returns the recorded result
            if self._final(package_id):
                raise Refusal("FINAL_DISPOSITION_EXISTS")               # a new operation or report id cannot make a second effect
            if any(d["report_hash"] == report_hash for d in ds):
                raise Refusal("REPORT_HASH_REUSED")
            if verdict in FINAL and any(d["build_id"] == build_id and d["verdict"] in FINAL for dd in self._p.dispositions.values() for d in dd):
                raise Refusal("ATTEMPT_ALREADY_HAS_FINAL_EFFECT", build_id)      # one final effect per admitted attempt, not merely per package string
            if self._order_final(a["order_id"]):
                raise Refusal("ORDER_TERMINAL_FINAL_DISPOSITION", a["order_id"])      # no new report (not even REVIEW_REQUIRED, and no successor of another package) once the order is audit-only
            if verdict in FINAL:
                pending = self._review_pending(a["order_id"], exclude_package=package_id)
                if pending is not None:
                    raise Refusal("ORDER_REVIEW_PENDING", pending)      # R7 s3: review pauses new acceptance while the other package's review is undecided
            if ds:
                if ds[0]["package_hash"] != package_hash:
                    raise Refusal("PACKAGE_HASH_CHANGED")
                if prior_report_hash != ds[-1]["report_hash"] or ds[-1]["verdict"] != "REVIEW_REQUIRED":
                    raise Refusal("SUCCESSOR_MUST_FOLLOW_CURRENT_REVIEW_REQUIRED")
                if (package_id, prior_report_hash) not in self._p.reviews:
                    raise Refusal("SUCCESSOR_NEEDS_REVIEW_DECISION")
            elif prior_report_hash is not None:
                raise Refusal("NO_PRIOR_REPORT")
            return REPORT_DISPOSITION, {"package_id": package_id, "package_hash": package_hash, "report_id": report_id, "report_hash": report_hash,
                                        "verdict": verdict, "build_id": build_id, "origin_grant": origin_grant, "prior_report_hash": prior_report_hash}
        self._commit(build)
        return self.current_disposition(package_id)

    def current_disposition(self, package_id):
        self._p.sync(self._j)
        ds = self._p.dispositions.get(package_id, [])
        return copy.deepcopy(ds[-1]) if ds else None

    def report_readback(self, package_id, report_hash):
        """Exact old-report readback returns the OLD record; the current disposition resolves through the chain (current_disposition)."""
        self._p.sync(self._j)
        r = next((d for d in self._p.dispositions.get(package_id, []) if d["report_hash"] == report_hash), None)
        return None if r is None else copy.deepcopy(r)


    # -- s6 strict Branch A: GENERIC fail-closed lease interface (R49). The real time-aware primitive and the clock qualification are HELD ----------------------
    @_recorded("LEASE_ADMIT_ATTEMPT")
    def lease_admit_attempt(self, *, port, deadline_ref, build_id, order_id, claim_id, creation_request_id, builder_grant, correction_parent=None):
        """Lease-dependent effect. `port` must provide `clock_domain_ref`, `config_generation` and `append_if_head_and_before(expected_head, kind, body, deadline_ref)`: ONE atomic conditional
        append that rejects at/after the deadline even when HEAD is unchanged (the primitive itself, not this module, owns that proof). Without a port the effect REFUSES; the plain journal
        append, a counter or a clock read before an ordinary CAS are never substituted. A port's claimed qualification is not proof here (CLAIMED_FIELDS_ONLY)."""
        if port is None:
            raise Refusal("LEASE_EFFECT_REFUSED_TIME_PRIMITIVE_UNQUALIFIED", "lease effect")
        for need in ("clock_domain_ref", "config_generation", "append_if_head_and_before"):
            if not hasattr(port, need):
                raise Refusal("LEASE_PORT_INCOMPLETE", need)
        deadline_ref = copy.deepcopy(deadline_ref)                              # detach the caller's nested input before any use
        dom, gen = (deadline_ref or {}).get("clock_domain_ref"), (deadline_ref or {}).get("config_generation")
        if not dom or gen is None or not isinstance(deadline_ref.get("deadline"), int) or isinstance(deadline_ref.get("deadline"), bool):
            raise Refusal("LEASE_DEADLINE_REF_UNBOUND", "deadline_ref")           # requester/builder cannot supply a bare deadline; the ref names source-owned domain/config
        if port.clock_domain_ref != dom or port.config_generation != gen:
            raise Refusal("LEASE_CLOCK_OR_CONFIG_DOMAIN_MISMATCH", "clock/config")
        binding = {"build_id": build_id, "order_id": order_id, "claim_id": claim_id, "creation_request_id": creation_request_id, "builder_grant": builder_grant, "correction_parent": correction_parent}
        for _ in range(self._max):
            head = self._basis()
            kind, body = self._admit_build(binding, head, deadline_ref)       # ALL ordinary validation runs BEFORE the port is asked
            if kind is None:
                return copy.deepcopy(self._p.attempts[build_id])
            try:
                rec = port.append_if_head_and_before(head, kind, copy.deepcopy(body), copy.deepcopy(deadline_ref))
            except HeadMismatch:
                continue
            self._p.apply(rec); self._writes += 1; return copy.deepcopy(self._p.attempts[build_id])
        raise Refusal("FENCE_RACE_EXHAUSTED")
