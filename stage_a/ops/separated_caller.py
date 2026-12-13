"""R41: a bounded ACTUAL caller that drives the separated materializer -> verifier -> acceptor child processes (`separated_handlers`) over reference-only jobs and returns an `Outcome`-shaped result for `Composition.accept_and_publish(accept_fn=...)`, so the committed SIM status projection, Core, Gateway and consumer path run over the acceptance the CHILD processes wrote to the SAME accepted journal / ClaimService store.
It stages only what the handlers read (manifest artifact, declared hashes, acceptance input, anchor) into the shared SIMULATION store; it reserves the claim authority via the real `reserve_authority`. It never runs the materializer/verifier/acceptor in this process, and any job that is not DONE within the bounded drain yields NOT ACCEPTED (no partial credit). Composition's NORMAL path is unchanged: it still runs all libraries in one process; this caller is the separated rehearsal path (SIMULATION only; no principal, deployment or provider)."""
import json, types
from ..errors import Refusal
from ..storage.byte_primitives import canonical_bytes, domain_hash
from ..storage.keys import artifact_key, accepted_materialization_key
from ..composer.expression.canonical_encoding import encode_manifest
from ..tracker.verification.independent_hashing import manifest_digest
from ..tracker.verification.stateful_verifier import probe_for
from ..tracker.quant_certification import certify
from ..tracker.quant_intake_adapter import reserve_authority, build_safe_intake_report
from ..clocks import FixedClock
from ..tracker.accepted_binding import bind_accepted
from . import workers as W
from . import separated_handlers as H
class SeparatedAcceptor:
    def __init__(self, supervisor, queue, store, journals, claims, anchor, admit_fn, *, reacquire_claims=None, max_drain=20):
        self._s, self._q, self._st, self._js, self._cl, self._an, self._admit, self._max, self._re = supervisor, queue, store, journals, claims, anchor, admit_fn, max_drain, reacquire_claims
    def _put(self, key, v):
        d = canonical_bytes(v)
        if not self._st.put_if_absent(key, d):
            g = self._st.get(key)
            if g is None or g[0] != d: raise Refusal(key, code="SEP_CALLER_STAGED_INPUT_CONFLICT")
    def _active(self, adm, pkg):
        """Read-time recheck of THIS operation's authority (not atomic: the release-between-recheck-and-effect window is HELD; staging is operation-bound so a loss there poisons nobody)."""
        c = self._cl.claim("CLAIM:" + pkg.request_id)
        if c is not None and c.get("state") == "CONSUMED": return True          # already spent by THIS request: the durable acceptance and evidence checks decide, no new authority is exercised
        return self._cl.authorizes(adm.subject_key, pkg.request_id) is True
    def _ptr(self, kind, h):
        g = self._st.get("sep/%s/%s" % (kind, h)); return None if g is None else H._hex_ref(g[0], "SEP_CALLER_POINTER_MALFORMED")      # R57 amendment 3 item 3: a retained pointer is 64 lowercase hex ASCII chars or a TYPED refusal, never a decode exception
    def _evidence(self, matH, rh, mh):
        """Re-derives (hash arithmetic over the retained bytes; nothing is rerun) that the pointers this caller followed lead to the exact content-addressed materialization record, the accepted-materialization copy, the verification receipt and the verifier handler's link. A pointer is a hint, never evidence."""
        from . import separated_handlers as H
        def need(key, code):
            g = self._st.get(key)
            if g is None: raise Refusal(key, code=code)
            return g[0]
        try:
            raw = need("sep/materialization/" + matH, "SEP_CALLER_MATERIALIZATION_EVIDENCE_ABSENT"); rec = H._load_canonical(raw, "SEP_CALLER_EVIDENCE_MALFORMED"); ver = H._load_canonical(need("sep/verification/" + rh, "SEP_CALLER_VERIFICATION_EVIDENCE_ABSENT"), "SEP_CALLER_EVIDENCE_MALFORMED")
            if need(accepted_materialization_key(matH), "SEP_CALLER_ACCEPTED_MATERIALIZATION_ABSENT") != raw: raise Refusal(matH, code="SEP_CALLER_ACCEPTED_MATERIALIZATION_DIFFERS")
            H._check_bindings(self._st, rh, matH, mh, rec, ver)
        except Refusal: raise
        except (ValueError, TypeError, KeyError, AttributeError): raise Refusal(matH, code="SEP_CALLER_EVIDENCE_MALFORMED")
    def __call__(self, pkg):
        try: return self._call(pkg)
        except Refusal as e:
            if e.code != "SEP_CALLER_POINTER_MALFORMED": raise
            return types.SimpleNamespace(accepted=None, admission=None, stage="SEP_CALLER_POINTER_MALFORMED")          # a malformed retained pointer is a typed outcome, never a decode exception; nothing is spent or appended on this path
    def _call(self, pkg):
        adm = self._admit(pkg)
        if not adm.admissible: return types.SimpleNamespace(accepted=None, admission=adm, stage="SEP_CALLER_NOT_ADMISSIBLE")
        if self._re is not None: self._re()           # the claims journal is single-writer per EPOCH: the child acceptor acquires its own epoch, which fences this caller's writer; the caller must re-acquire (explicitly supplied) before its next claim write
        claim = reserve_authority(self._cl, pkg, adm)
        if claim is None: return types.SimpleNamespace(accepted=None, admission=adm, stage="SEP_CALLER_AUTHORITY_NOT_RESERVED")
        if claim.get("state") not in ("BOUND", "CONSUMED"):         # R57 item 2: claims.reserve returns the EXISTING row for a replayed request even when it was RELEASED/ABANDONED; a stale request must be refused BEFORE it stages anything keyed by manifest (it would block a valid same-manifest request)
            return types.SimpleNamespace(accepted=None, admission=adm, stage="SEP_CALLER_CLAIM_NOT_ACTIVE:" + str(claim.get("state")))
        raw = encode_manifest(adm.manifest); mh = manifest_digest(raw); fk = adm.feature_key
        opid = H.operation_id(pkg.request_id, pkg.attempt_id, mh)         # operation-bound staging/job identity: two operations over the SAME manifest never share a staged acceptance input or an accept job
        cert = certify(adm.manifest, probe_for(raw)); rep = build_safe_intake_report(pkg, adm, clock=FixedClock(), verdict="ACCEPT_FOR_REGISTRY", identity_decision="NEW_CANONICAL_FEATURE", registry_ref="PROPOSED:" + fk.key())
        if not self._active(adm, pkg): return types.SimpleNamespace(accepted=None, admission=adm, stage="SEP_CALLER_AUTHORITY_LOST_BEFORE_STAGING")          # lost authority is refused BEFORE anything is staged
        if not self._st.put_if_absent(artifact_key(mh), raw) and (self._st.get(artifact_key(mh)) or (None,))[0] != raw: raise Refusal(mh, code="SEP_CALLER_STAGED_INPUT_CONFLICT")
        self._put("sep/declared/" + mh, {"manifest_hash": mh, "graph_hash": pkg.declared_graph_hash, "program_hash": pkg.declared_program_hash, "scope_key": fk.key()})
        staged = {"manifest_hash": mh, "operation": opid, "request_id": pkg.request_id, "attempt_id": pkg.attempt_id, "instrument": fk.scope.instrument, "timeframe": fk.scope.timeframe, "feature_id": fk.feature_id, "feature_version": fk.feature_version, "cert_hash": cert.cert_hash, "report_hash": rep["FINAL_REPORT_HASH"]}
        self._put("sep/acceptin/" + opid, staged); sdig = H.acceptin_digest(staged)          # derived here from what THIS caller staged, carried in the job, re-checked by the child before any spend
        self._put("sep/anchor", {"issuers": sorted(self._an.issuer_ids), "binding": self._an.source_binding_hash})
        tag = mh[:12]; otag = opid[:12]
        def bound(matH_, rh_):
            """The accepted record and ALL retained evidence for this operation, derived NOW (the consumption witness is read AFTER acceptance, never before it; a required None is a refusal, never a skipped check)."""
            r_, b_ = bind_accepted(self._js.journal(fk.namespace()), feature_key=fk, manifest_hash=mh, attempt_id=pkg.attempt_id,
                                   expect=dict(verification_hash=rh_, materialization_hash=matH_, certification_hash=cert.cert_hash, safe_intake_report_hash=rep["FINAL_REPORT_HASH"]))      # no record yet => ACCEPTED_RECORD_MISSING (the caller then runs its own jobs)
            wit = self._cl.consumed_record("CLAIM:" + pkg.request_id)          # read AFTER the acceptance exists; once a record is bound a missing/foreign witness is a refusal, never a skipped check
            if wit is None: raise Refusal(pkg.request_id, code="SEP_CALLER_CLAIM_WITNESS_ABSENT")
            if b_.get("claim_witness") != "claims#%d:%s" % (wit.seq, wit.record_hash): raise Refusal("claim_witness", code="ACCEPTED_RECORD_BINDING_MISMATCH")
            if wit.body().get("identity_ref") != fk.key(): raise Refusal(fk.key(), code="SEP_CALLER_WITNESS_NOT_FOR_THIS_FEATURE")
            self._evidence(matH_, rh_, mh)
            return r_, b_
        def refuse(stage): return types.SimpleNamespace(accepted=None, admission=adm, stage=stage)
        def run_own(job):
            """Submit THIS operation's own job and require ITS result by idempotency key; other jobs' results (extra, unrelated, dead) never count for or against it."""
            self._q.submit(job); res = dict(self._s.run_until_idle(self._max)); return res.get(job.idempotency_key)
        # Durable evidence first: an acceptance already bound to THIS operation is the outcome (warm/cold retry), with no job result required and no new effect.
        matH = self._ptr("mat-by-manifest", mh); rh = None if matH is None else self._ptr("ver-by-mat", matH)
        if rh is not None:
            try: rec, _ = bound(matH, rh); return types.SimpleNamespace(accepted=rec, admission=adm, stage="SEPARATED_ACCEPTED", matH=matH, rh=rh)
            except Refusal as e:
                if e.code != "ACCEPTED_RECORD_MISSING": return refuse("SEP_CALLER_ACCEPTED_RECORD_NOT_BOUND:" + e.code)
        if matH is None:
            st = run_own(W.Job("m-" + tag, "tracker.materialize", "idem-m-" + tag, (("manifest", mh),))); matH = self._ptr("mat-by-manifest", mh)
            if matH is None: return refuse("SEP_CALLER_JOB_NOT_DONE:m-%s=%s" % (tag, st))
        rh = self._ptr("ver-by-mat", matH)
        if rh is None:
            st = run_own(W.Job("v-" + tag, "tracker.verify", "idem-v-" + tag, (("materialization", matH), ("declared", mh)))); rh = self._ptr("ver-by-mat", matH)
            if rh is None: return refuse("SEP_CALLER_JOB_NOT_DONE:v-%s=%s" % (tag, st))
        if not self._active(adm, pkg): return refuse("SEP_CALLER_AUTHORITY_LOST_BEFORE_ACCEPT_JOB")          # recheck before the one-shot job is submitted (not atomic: a release after this read is HELD)
        st = run_own(W.Job("a-" + otag, "tracker.accept", "idem-a-" + otag, (("verification", rh), ("materialization", matH), ("acceptin", opid), ("acceptdigest", sdig))))
        try: rec, _ = bound(matH, rh)
        except Refusal as e: return refuse("SEP_CALLER_ACCEPTED_RECORD_NOT_BOUND:%s:a-%s=%s" % (e.code, tag, st))
        return types.SimpleNamespace(accepted=rec, admission=adm, stage="SEPARATED_ACCEPTED", matH=matH, rh=rh)
