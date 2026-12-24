"""R98 item 10 (SIM ONLY; CODER_AUTHORED; NOT production; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; `qualified` is always False; no production adoption API, no Gateway change, no migration).
ONE explicit OPT-IN strict integrated entry over the REAL Feed, Gateway, FW receiver and the augmented consume (`SimFwMlConsume` -> `MLConsumerPath`). Tests supply FIXTURES only (a world, a ledger, an authoritative ancestry source). Nothing older is flipped: the optional demonstrations stay PARTIAL.
BEFORE any augmented effect it requires (1) a STRICT provider bound to the ledger and anchor this entry was constructed with (a plain callable, a re-created provider or a foreign ledger is refused: no `RB()` substitution) and (2) an AUTHORITATIVE ancestry source whose evidence is complete under `integrated_problems` with an independently CARRIED pin. A refusal here writes nothing.
The effect then runs through the consume, which re-reads provider, ancestry, authority, Health and approval at one final effect instant on fresh and prepared runs. `report()` states HISTORICAL completeness and CURRENT eligibility separately, with reasons, and names the sources that stay unresolved (it does not stop at the provider head)."""
from stage_a.errors import Refusal
from . import sim_provider as PV, sim_ancestry as AN
LABEL = "STRICT_INTEGRATED_SIM_UNQUALIFIED"
UNRESOLVED = ("HS_SYNTHETIC_INPUT: the Health supplier input is a synthetic fixture, not a governed source", "RIGHTS_AT_USE: no governed rights policy is appointed; the SIM rights state is a fixture", "PROVIDER_PROVENANCE: the provider ledger is a synthetic in-process ledger; real provenance appointment stays with Sallah and the storage/publisher owners",
              "CROSS_PROCESS_PUBLICATION: no cross-process conditional write exists in the SIM store", "GENERAL_NUMERIC_ORACLE: no governed general positive oracle (bounded SIM comparison only)")
def _held(code, what=""): raise Refusal(str(what), code="SIM_INTEGRATED_" + code + "_HELD")
class StrictIntegrated:
    def __init__(self, consume, ledger, anchor, ancestry_source):
        self.c, self.ledger, self.anchor, self.src = consume, ledger, anchor, ancestry_source; self._provider = PV.StrictProvider(ledger, anchor)
    def provider(self): return self._provider      # the ONLY provider this entry accepts (its identity is this object)
    def _preconditions(self, readback):
        if not PV.is_strict(readback): _held("PROVIDER_NOT_STRICT", type(readback).__name__)
        if readback is not self._provider or readback.ledger is not self.ledger or readback.anchor is not self.anchor: _held("PROVIDER_SUBSTITUTED", "not the provider bound at construction")
        if type(self.anchor) is not PV.Anchor or type(readback.anchor) is not PV.Anchor: _held("ANCHOR_MISSING_OR_FOREIGN", type(self.anchor).__name__)      # R100 item 14: the carried anchor is part of the entry; clearing it (`entry.anchor = None`) is a hold, not a silently eligible entry
        if not callable(self.src): _held("ANCESTRY_SOURCE_NOT_AUTHORITATIVE", type(self.src).__name__)
        try: tok = AN.source_token(self.src)
        except LookupError as e: raise Refusal("ancestry", code="SIM_INTEGRATED_ANCESTRY_SOURCE_LOST_HELD") from e
        if tok is None: _held("ANCESTRY_SOURCE_NOT_FENCED", "R99: a strict integrated run needs a versioned authoritative source (its effect instant is fenced by the token)")
        try: g, pin = self.src()
        except Exception as e: raise Refusal("ancestry", code="SIM_INTEGRATED_ANCESTRY_SOURCE_LOST_HELD") from e
        P = AN.integrated_problems(g, pin)
        if P: _held("ANCESTRY_INCOMPLETE", ",".join(P))
    def run(self, accepted_upstream=None):
        self._preconditions(self._provider)
        self.c.strict_integrated = True; self.c.require_ancestry_when_strict = True
        return self.c.consume(readback=self._provider, accepted_upstream=accepted_upstream or self.c.learned_basis(), ancestry=self.src)
    def _ancestry_current(self, req):
        """-> "ELIGIBLE" | "HELD:<code>" | "SOURCE_LOST" | "UNKNOWN:<type>"; pure reads; equal to what `consume` would accept AND to the binding frozen in the request when there is one"""
        c = self.c; prev = c.strict_integrated; c.strict_integrated = True
        try:
            bound = c._ancestry_check(self.src)
            if "ancestry" in req and bound != req["ancestry"]: return "HELD:ANCESTRY_DIFFERS_FROM_THE_BOUND_ONE"
            return "ELIGIBLE"
        except Refusal as e: return "SOURCE_LOST" if "SOURCE_LOST" in e.code else "HELD:" + e.code
        except Exception as e: return "UNKNOWN:" + type(e).__name__
        finally: c.strict_integrated = prev
    def _decision_current(self, pre, req):
        """the decision (approvals, rights, Health, accepted upstream) recomputed NOW against the frozen one, authority excluded (it is reported apart)"""
        if pre is None or "accepted" not in req: return "NO_REQUEST_TO_CHECK"
        from .sim_ml_composition import _canon
        try:
            now = self.c._decision(self.c._issued(), tuple(req["accepted"]), authority=False)
            bad = sorted(k for k in pre["decision"] if k != "authority" and _canon(pre["decision"][k]) != _canon(now.get(k)))
            return "ELIGIBLE" if not bad else "HELD:DECISION_DIFFERS:" + ",".join(bad)
        except Refusal as e: return "HELD:" + e.code
        except Exception as e: return "UNKNOWN:" + type(e).__name__
    def report(self):
        """-> {label, qualified, history, current, unresolved}. HISTORY is what the durable record proves; CURRENT is whether a NEW use would be eligible now. A revoked provider never turns a complete history corrupt."""
        c = self.c; h = c.read(); cur = {}
        try:
            ident = c.identity(c._issued()); com = c._load(c._k(ident[0], "commit")); pre = c._load(c._k(ident[0], "prepared")); req = (pre or {}).get("request", {})
        except Refusal: com = pre = None; req = {}
        if req.get("readback_args"):
            try: self._provider(req["readback_args"][0], req["readback_args"][1], c._event()); cur["provider"] = "ELIGIBLE"
            except Refusal as e: cur["provider"] = e.code
        else: cur["provider"] = "NO_REQUEST_TO_CHECK"
        try: self._preconditions(self._provider); cur["entry"] = "ELIGIBLE"
        except Refusal as e: cur["entry"] = "HELD:" + e.code      # R100 item 14: the report applies the ENTRY's own preconditions (strict provider bound at construction, carried anchor, fenced authoritative source, complete integrated evidence), not only the provider read
        cur["record"] = "ELIGIBLE" if h["status"] != "INCONSISTENT" else "HELD:STORED_RECORD_INCONSISTENT:" + ",".join(str(x) for x in h.get("problems", [])[:3])[:120]      # R120 (item 3): a stored prepared/commit record that fails its own validation (the run refuses it) is never a CURRENT-eligible use; history keeps what it proves
        cur["ancestry"] = self._ancestry_current(req)      # R99 item 12: the SAME classification, world binding and strict-integrated checks a run applies (R98 only ran `integrated_problems`, which does not compare the pin digest: a corrupted pin read ELIGIBLE while a run refused it)
        cur["decision"] = self._decision_current(pre, req)      # R99: the approvals / rights / Health / accepted upstream decision a run recomputes at its effect instant
        cur["health"] = c.health_current()      # R101 item 21: the SAME Health decision a run repeats at its effect instant; a committed record stays HISTORICAL success while its CURRENT eligibility turns false
        try: fst = c.f.read()["status"]; cur["feed_prerequisite"] = "ELIGIBLE" if fst == "COMPLETE_VERIFIED" else "HELD:FEED_" + str(fst)      # R101 item 22: a lost Feed prerequisite makes the CURRENT use ineligible (history keeps what it proves)
        except Exception as e: cur["feed_prerequisite"] = "UNKNOWN:" + type(e).__name__
        if getattr(c, "connected", False): cur["recovery"] = c.f.current_recovery()      # R104: a connected object's CURRENT eligibility also needs the Feed's recovery basis current NOW (never LEGACY_ABSENT)
        if getattr(c, "joint_strict", False): cur["joint"] = c.joint_current()      # R103: in the explicit strict joint mode the CURRENT eligibility needs the exact joint approval now (history keeps what it proves)
        ev, problems = c.f.w.auth.effect_state(); a = (com or {}).get("authority")
        cur["authority"] = ("ELIGIBLE" if a and (ev.epoch, ev.digest) == (a[0], a[1]) else "MOVED_SINCE_THE_COMMIT") if not problems else problems[0]
        cur["eligible"] = all(v == "ELIGIBLE" for k, v in cur.items())
        try: h2 = c.health_current(); j2 = c._joint_read() if getattr(c, "joint_strict", False) else None; ev2, pr2 = c.f.w.auth.effect_state()      # R105 item 1: the decision is read AGAIN and must be the same one: a Health, joint-row or authority state that changed while the decision was being assembled is no instant at which every part held
        except Exception as e: h2 = "UNKNOWN:" + type(e).__name__; j2 = None; ev2 = None
        if cur["eligible"] and (h2 != cur["health"] or (j2 is not None and j2[0] != cur.get("joint")) or (ev2 is not None and (ev2.epoch, ev2.digest) != (ev.epoch, ev.digest))): cur["decision_stable"] = "HELD:TORN_DECISION"; cur["eligible"] = False
        return {"label": LABEL, "qualified": False, "history": {"status": h["status"], "effects": h["effects"], "strict_request": req.get("provider_strict") is True, "ancestry_bound": "ancestry" in req}, "current": cur, "joint_mode": "STRICT" if getattr(c, "joint_strict", False) else "LEGACY_ABSENT", "unresolved": list(UNRESOLVED)}
