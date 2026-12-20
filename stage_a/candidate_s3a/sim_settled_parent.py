"""R112 (10/11, SIM; CODER_AUTHORED; `qualified` False; imports nothing from fw/ml/tests): the strict-profile V6 PARENT SETTLEMENT port. For each consumer side it (1) ADMITS the declared child sub-calls (a, b) through the feed's OWN Gateway before the principal window, (2) after the principal window is decided, re-reads the children through the SAME Gateway (genuine resolution, no seeded outcome), ISSUES the parent response with the supplied `ResponseIssuer`, recovers it with a FRESH issuer built from the durable store, requires the governed-exact policy status and READS IT BACK against the actual outcome - all BEFORE the receiver (Composition.deliver / deliver_ml call `admit` / `settle`). `gate(kind, where)` is the V5 response gate over the same evidence: a preflight `LEG` asks only that the side is declared; every later effect needs the side to have settled AND a fresh recover to return the identical package hash (never a stored boolean). LABEL: the registry, issuer ports, policy authority and child entries are SUPPLIED SIM values, not governed sources; no invented authority, clock, provider, rights or storage."""
from ..errors import Refusal
class SettledParent:
    def __init__(self, *, gateway_of, issuer_for, sides, query_asof):
        if not callable(gateway_of) or not callable(issuer_for) or type(sides) is not dict or not sides or set(sides) - {"FW", "ML"} or type(query_asof) is not int: raise Refusal("settled_parent", code="SIM_SETTLED_PARENT_MALFORMED_HELD")
        for s in sides.values():
            if set(s) != {"parent", "keys", "subs", "children", "context", "principal"} or len(s["subs"]) != 3 or len(s["keys"]) != 3 or len(s["children"]) != 2: raise Refusal("settled_parent", code="SIM_SETTLED_PARENT_MALFORMED_HELD")
        import copy
        self._g, self._iss, self.sides, self.asof = gateway_of, issuer_for, sides, query_asof; self.issued = {}; self.log = []; self._pre = {}
        self._own = copy.deepcopy(sides); self._seal = repr(self._own)      # R113 (1): the declaration is OWNED (deep copy) at construction; every operation uses the owned copy and refuses if the caller's dict was edited afterwards
    def _chk(self):
        if repr(self.sides) != self._seal: raise Refusal("settled_parent", code="SIM_SETTLED_PARENT_DECLARATION_CHANGED_HELD")
    DECLARED = "settle/declared-request"
    def _declared(self, g):
        """R115 (item 2): the EXACT registered manifest of EVERY declared leg, as the issuer persists a manifest (horizon, as-of interval, features, policy ... all of it), canonically serialised"""
        import json
        from ..gateway import response_issue as RI
        ms = getattr(getattr(self._iss(g), "_r", None), "_m", {}); out = {}
        for side, sd in self._own.items():
            m = ms.get(sd["parent"])
            if m is None: raise Refusal(side, code="SIM_SETTLED_PARENT_REGISTRY_MANIFEST_NOT_AVAILABLE_HELD")
            out[side] = RI._manifest_enc(m)
        return json.dumps(out, sort_keys=True, default=repr, separators=(",", ":")).encode()
    def _record_declared(self, g):
        """the FIRST admission durably records the full declared request of ALL legs (write-once); every later call compares the registry to that record"""
        dur = getattr(self._iss(g), "_dur", None)
        if dur is None: return
        data = self._declared(g); dur.put_if_absent(self.DECLARED, data); got = dur.get(self.DECLARED)
        if got is None or got[0] != data: raise Refusal("declared", code="SIM_SETTLED_PARENT_REGISTERED_REQUEST_DIFFERS_FROM_THE_RECORDED_ONE_HELD")
    def declare(self):
        """R115 (item 2): called by the feed at the START of a run (before any row, use or issue effect): the full declared request of every leg is durably recorded once; a run or reopen under a changed registry then holds before any effect"""
        self._chk(); g = self._g()
        if g is None: raise Refusal("settled_parent", code="SIM_SETTLED_PARENT_GATEWAY_NOT_AVAILABLE_HELD")
        self._check_declared(g); self._record_declared(g)
    def _check_membership_map(self, g, sd):
        """R116 (item 9): the stored parent's sub-request mapping (key -> sub id) must be EXACTLY the declared one, in the declared order of keys, read from the record with zero effects (a swap of two sub ids keeps the set but changes who is who)"""
        from ..gateway import response_issue as RI
        got = getattr(self._iss(g), "_dur").get("issue/package/" + sd["parent"])
        if got is None: return
        rec = RI._dec(got[0], sd["parent"]); ids = rec.get("sub_ids", []) if type(rec) is dict else None      # an ABSENT key is the old empty-membership difference (unchanged code)
        if type(ids) is not list or not all(type(e) is list and len(e) >= 2 and type(e[-1]) is str and all(type(x) in (str, int) for x in e[:-1]) for e in ids): raise Refusal(sd["parent"], code="SIM_SETTLED_PARENT_STORED_PLAN_SHAPE_HELD")      # R118 (item 5): the plan shape is validated BEFORE membership (a malformed member was an IndexError / TypeError)
        recmap = {tuple(e[:-1]): e[-1] for e in ids}
        if recmap != {tuple(k): sub for k, sub in zip(sd["keys"], sd["subs"])} or len(ids) != len(sd["subs"]): raise Refusal(sd["parent"], code="SIM_SETTLED_PARENT_STORED_MEMBERSHIP_DIFFERS_FROM_THE_DECLARED_HELD")
        reg = getattr(getattr(self._iss(g), "_r", None), "_parent", {})
        for key, sub in recmap.items():
            if sub in reg and reg[sub] != sd["parent"]: raise Refusal(sd["parent"], code="SIM_SETTLED_PARENT_STORED_MEMBERSHIP_DIFFERS_FROM_THE_DECLARED_HELD")
    def _cold_final_check(self, g, side, sd):
        """R117 (item 9; effect-free; SIM): every ALREADY STORED final of the declared legs (children a, b and the principal) is read from `g.final_store` and compared, from the inputs and not from the delivered object, with the durable issued parent: the declared identity must be the one the store holds for (side, sub); the record's sub-request map, its outcome-bind pair [repr(key), hash of the canonical key and outcome] and its delivered pair [*key, delivered hash] must equal the values derived from the stored final. A record whose own check digest was recomputed after an edit is therefore still refused. Nothing is written, issued or registered."""
        from ..gateway import response_issue as RI
        it = self._iss(g); rec = RI._dec(it._dur.get("issue/package/" + sd["parent"])[0], sd["parent"]); rec.pop("check", None)
        idents = [c[1] for c in sd["children"]] + [sd["principal"]]; fs = g.final_store
        sub_ids = rec.get("sub_ids"); ob = rec.get("outcome_bind"); dl = rec.get("delivered")
        if type(sub_ids) is not list or type(dl) is not list or (ob is not None and type(ob) is not list): raise Refusal(side, code="SIM_SETTLED_PARENT_COLD_FINAL_DIFFERS_FROM_THE_RECORD_HELD")
        for key, sub, ident in zip(sd["keys"], sd["subs"], idents, strict=True):
            out = fs.outcome_for(ident)
            if out is None: continue      # not yet stored: compared when it is re-admitted (a partial history is legitimate)
            if fs.identity_of(side, sub) != ident: raise Refusal(side, code="SIM_SETTLED_PARENT_COLD_FINAL_IDENTITY_DIFFERS_HELD")
            if [*key, sub] not in sub_ids: raise Refusal(side, code="SIM_SETTLED_PARENT_COLD_FINAL_DIFFERS_FROM_THE_RECORD_HELD")
            if ob is not None and [repr(key), it._h({"k": RI._canon(key), "o": RI._canon(out)})] not in ob: raise Refusal(side, code="SIM_SETTLED_PARENT_COLD_FINAL_DIFFERS_FROM_THE_RECORD_HELD")
            have = [x for x in dl if x[:-1] == list(key)]
            if hasattr(out, "delivered_feature_hash"):
                if have != [[*key, out.delivered_feature_hash.hex()]]: raise Refusal(side, code="SIM_SETTLED_PARENT_COLD_FINAL_DIFFERS_FROM_THE_RECORD_HELD")
            elif have: raise Refusal(side, code="SIM_SETTLED_PARENT_COLD_FINAL_DIFFERS_FROM_THE_RECORD_HELD")
    def _check_declared(self, g, plan_recorded=False):
        dur = getattr(self._iss(g), "_dur", None); got = None if dur is None else dur.get(self.DECLARED)
        if dur is not None and got is None and plan_recorded: raise Refusal("declared", code="SIM_SETTLED_PARENT_DECLARED_RECORD_MISSING_AFTER_EFFECTS_HELD")      # R116 (item 9): a resume has a RECORDED PLAN, which is created after the declaration, so an ABSENT declaration is a LOSS, never a first run: it is never recreated under the current registry
        if got is not None and got[0] != self._declared(g): raise Refusal("declared", code="SIM_SETTLED_PARENT_REGISTERED_REQUEST_DIFFERS_FROM_THE_RECORDED_ONE_HELD")
    def _bound(self, g, side):
        """R113 (1): the declared request membership and context are checked against the INDEPENDENT registry the issuer holds (the issued parent's manifest and its bound sub-calls), not against the declaration alone"""
        self._chk(); self._check_declared(g); sd = self._own[side]; reg = getattr(self._iss(g), "_r", None); m = getattr(reg, "_m", {}).get(sd["parent"]); par = getattr(reg, "_parent", None)
        if m is None or par is None: raise Refusal(side, code="SIM_SETTLED_PARENT_REGISTRY_MANIFEST_NOT_AVAILABLE_HELD")
        if {k for k, v in par.items() if v == sd["parent"]} != set(sd["subs"]): raise Refusal(side, code="SIM_SETTLED_PARENT_MEMBERSHIP_DIFFERS_FROM_THE_REGISTRY_HELD")
        c = sd["context"]
        if m.consumer != side or any(c.get(f) != getattr(m, f) for f in ("build", "run", "attempt", "policy")): raise Refusal(side, code="SIM_SETTLED_PARENT_CONTEXT_DIFFERS_FROM_THE_MANIFEST_HELD")
        return sd
    def _fresh(self, side):
        """the SAME full evidence verify_stored needs, without recording anything: declaration unchanged, registry-bound, parent recovered by a fresh issuer, governed-exact, stored principal final present, readback against the actual outcome; returns the recovered package hash"""
        g = self._g(); sd = self._bound(g, side); j = self._iss(g); pkg = j.recover(sd["parent"])
        from ..gateway.response_issue import GOVERNED_EXACT
        if j.policy_status(sd["parent"]) != GOVERNED_EXACT: raise Refusal(side, code="SIM_SETTLED_PARENT_POLICY_NOT_GOVERNED_EXACT_HELD")
        out = g.final_store.outcome_for(sd["principal"])
        if out is None: raise Refusal(side, code="SIM_SETTLED_PARENT_NO_STORED_PRINCIPAL_FINAL_HELD")
        j.readback(sd["subs"][2], side, pkg, dict(sd["context"]), g.outcome(sd["subs"][2], side) or out)
        return pkg.package_hash
    def validity(self):
        """history (what this process once settled) is kept apart from CURRENT validity: `current` is True only when the SAME full evidence that verify_stored and the gate need still holds now (R114: it used to compare only the recovered hash)"""
        out = {}
        for side, h in self.issued.items():
            try: cur = self._fresh(side) == h; why = None if cur else "PACKAGE_HASH_DIFFERS"
            except Refusal as e: cur = False; why = e.code
            out[side] = {"settled_in_history": True, "current": cur, "why_not_current": why}
        return out
    def principals(self):
        """the declared per-operation expectation bound up front (profile V6): the principal window identity and BOTH child identities per side"""
        from .sim_feed import _ident
        self._chk()
        return {k: {"principal": _ident(s["principal"]), "children": [_ident(c[1]) for c in s["children"]]} for k, s in self._own.items()}
    def _side(self, request_id, identity):
        self._chk(); side = getattr(identity, "consumer_id", None); sd = self._own.get(side)
        if sd is None or request_id != sd["subs"][2]: raise Refusal(str(request_id), code="SIM_SETTLED_PARENT_UNDECLARED_REQUEST_HELD")
        return side, sd
    def _children(self, g, sd, inst, tf, step, fence):
        out = []
        for sub, fid, dep, tgt in sd["children"]:
            try: out.append(g.resolve_window(sub, fid, dep, inst, tf, step, fence, None, target_instrument=tgt))
            except Refusal as e:
                if e.code != "RESOLUTION_BEFORE_SETTLEMENT": raise      # the pending admission is the ONLY tolerated refusal; anything else is the child's real result
                out.append(None)
        return out
    def admit(self, request_id, identity, inst, tf, step, fence):
        side, sd = self._side(request_id, identity); g = self._g(); self._bound(g, side); self._record_declared(g); self._pre[side] = g.final_store.outcome_for(sd["principal"]) is not None      # was the principal final ALREADY stored before this call (a replay / adoption), or is this call about to decide it
        self._children(g, sd, inst, tf, step, fence); self.log.append(("ADMIT", side))
    def settle(self, request_id, identity, d, inst=None, tf=None, step=None, fence=None):
        side, sd = self._side(request_id, identity); g = self._g(); self._bound(g, side)
        if inst is not None:
            if any(o is None for o in self._children(g, sd, inst, tf, step, fence)): raise Refusal(side, code="SIM_SETTLED_PARENT_CHILD_NOT_DECIDED_HELD")
        sub = dict(zip(sd["keys"], sd["subs"])); it = self._iss(g)
        try: pkg = it.recover(sd["parent"])
        except Refusal as e:
            if e.code != "CONSUMER_RESPONSE_NOT_ISSUED": raise
            if self._pre.get(side, True): raise Refusal(side, code="SIM_SETTLED_PARENT_STORED_FINAL_WITHOUT_AN_ISSUED_PARENT_HELD") from e      # NO silent recreation: a final stored BEFORE this call whose parent is gone (or never issued) is held, never re-issued
            pkg = it.issue(sd["parent"], sub, query_asof=self.asof)
        j = self._iss(g); j.recover(sd["parent"])
        from ..gateway.response_issue import GOVERNED_EXACT
        if j.policy_status(sd["parent"]) != GOVERNED_EXACT: raise Refusal(side, code="SIM_SETTLED_PARENT_POLICY_NOT_GOVERNED_EXACT_HELD")
        j.readback(request_id, side, pkg, dict(sd["context"]), d)
        self.issued[side] = pkg.package_hash; self.log.append(("SETTLED", side))
    def verify_stored(self, side):
        """cold-reopen / replay path: the leg was settled by an EARLIER process, so this process never ran `settle`. The parent is recovered by a FRESH issuer from the durable store, must be governed-exact, and is read back against the STORED principal final of the feed's own Gateway; only then is the side recorded as settled here. Any refusal leaves the side unsettled (the gate then holds)"""
        g = self._g(); sd = self._bound(g, side); j = self._iss(g); pkg = j.recover(sd["parent"])
        from ..gateway.response_issue import GOVERNED_EXACT
        if j.policy_status(sd["parent"]) != GOVERNED_EXACT: raise Refusal(side, code="SIM_SETTLED_PARENT_POLICY_NOT_GOVERNED_EXACT_HELD")
        out = g.final_store.outcome_for(sd["principal"])
        if out is None: raise Refusal(side, code="SIM_SETTLED_PARENT_NO_STORED_PRINCIPAL_FINAL_HELD")
        j.readback(sd["subs"][2], side, pkg, dict(sd["context"]), g.outcome(sd["subs"][2], side) or out)
        self.issued[side] = pkg.package_hash; self.log.append(("RECOVERED", side))
    def preflight_stored(self, plan_recorded=False):
        """R114 (item 9): called by Feed.resume BEFORE any sibling effect. Every side whose principal final is ALREADY stored must have a DURABLE issued-parent record; otherwise the whole resume is held with the specific code and NO use, row, issue or receipt is written for ANY side. Only EXISTENCE is checked here: a cold-opened Gateway has not yet adopted its finals, so recovery and readback (which need the adopted outcomes) stay where they were, after adoption. Writes nothing."""
        g = self._g(); self._chk(); dur = getattr(self._iss(g), "_dur", None)
        for side, sd in self._own.items():      # the older, more specific hold stays first: a stored principal final with NO durable issued parent
            if g.final_store.outcome_for(sd["principal"]) is not None and (dur is None or dur.get("issue/package/" + sd["parent"]) is None): raise Refusal(side, code="SIM_SETTLED_PARENT_STORED_FINAL_WITHOUT_AN_ISSUED_PARENT_HELD")
        self._check_declared(g, plan_recorded)      # R115 (item 2); R116: a resume has a RECORDED PLAN, which is created after the declaration, so a missing declaration is a loss: the full recorded request of EVERY leg is compared with the registry BEFORE any effect
        for side, sd in self._own.items():
            if dur is not None and dur.get("issue/package/" + sd["parent"]) is not None:      # R115: a durable issued parent is structurally validated (self-check, decode, population, manifest = the registered one) with ZERO writes before any sibling effect, so a corrupt record is held before the core changes
                self._bound(g, side); self._check_membership_map(g, sd); self._iss(g).validate_stored(sd["parent"])      # R116: the FULL recovery validation, zero effects
                self._cold_final_check(g, side, sd)      # R117 (item 9): the stored finals are read from the feed's OWN final store (a cold Gateway has not adopted them, so validate_stored cannot see them) and compared with the record, BEFORE any admission that writes
            if g.final_store.outcome_for(sd["principal"]) is None: continue
            self._bound(g, side)
            if dur is None or dur.get("issue/package/" + sd["parent"]) is None: raise Refusal(side, code="SIM_SETTLED_PARENT_STORED_FINAL_WITHOUT_AN_ISSUED_PARENT_HELD")
    def gate(self, kind, where):
        self._chk(); sd = self._own.get(kind)
        if sd is None: return False
        self._bound(self._g(), kind); self._record_declared(self._g())      # R115: the FIRST pre-effect check of a run records the full declared request of every leg (write-once); later runs compare to it
        if str(where).startswith("LEG") or where == "EFFECT_RECORD": return True      # preflight of a leg, and the Tracker's OWN recording of the calculated value (an ML-only feed records BEFORE it consumes): neither is a consumer effect of the parent response; EVERY other effect needs the settled, freshly recovered parent
        h = self.issued.get(kind)
        if h is None and self._g().final_store.outcome_for(sd["principal"]) is None: return True      # this side has stored NO principal final in the feed's own Gateway: it has consumed nothing, so no consumer effect of its parent can exist yet (a mid-operation resume before the second leg); the moment a final is stored, the settled + fresh-recover proof below is required
        if h is None:
            try: self.verify_stored(kind)
            except Refusal: return False
            h = self.issued.get(kind)
        try: return self._iss(self._g()).recover(sd["parent"]).package_hash == h
        except Refusal: return False
