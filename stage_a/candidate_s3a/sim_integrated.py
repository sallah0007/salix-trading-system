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
        if not callable(self.src): _held("ANCESTRY_SOURCE_NOT_AUTHORITATIVE", type(self.src).__name__)
        try: g, pin = self.src()
        except Exception as e: raise Refusal("ancestry", code="SIM_INTEGRATED_ANCESTRY_SOURCE_LOST_HELD") from e
        P = AN.integrated_problems(g, pin)
        if P: _held("ANCESTRY_INCOMPLETE", ",".join(P))
    def run(self, accepted_upstream=None):
        self._preconditions(self._provider)
        self.c.strict_integrated = True; self.c.require_ancestry_when_strict = True
        return self.c.consume(readback=self._provider, accepted_upstream=accepted_upstream or self.c.learned_basis(), ancestry=self.src)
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
        try: g, pin = self.src(); P = AN.integrated_problems(g, pin); cur["ancestry"] = "ELIGIBLE" if not P else "HELD:" + ",".join(P)
        except Exception: cur["ancestry"] = "SOURCE_LOST"
        ev, problems = c.f.w.auth.effect_state(); a = (com or {}).get("authority")
        cur["authority"] = ("ELIGIBLE" if a and (ev.epoch, ev.digest) == (a[0], a[1]) else "MOVED_SINCE_THE_COMMIT") if not problems else problems[0]
        cur["eligible"] = all(v == "ELIGIBLE" for k, v in cur.items())
        return {"label": LABEL, "qualified": False, "history": {"status": h["status"], "effects": h["effects"], "strict_request": req.get("provider_strict") is True, "ancestry_bound": "ancestry" in req}, "current": cur, "unresolved": list(UNRESOLVED)}
