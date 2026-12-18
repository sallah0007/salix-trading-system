"""R101 item 21 (SIM; CODER_AUTHORED; no Health, Gateway or Core change; imports nothing from fw/ml/tests).
WHY. The ML consumer path asks the Health impact supplier ONCE (`MLConsumerPath.consume` -> `health.decide(dataset_manifest_id, "ML", entry)`), on a DISPOSABLE staging, BEFORE the SIM's own effect instant. A Health change after that single clean read (a failed subject appearing, the supply raising) was never seen: reproduced on R100 (tools/evidence/r101_repro_before.txt, section 21) as ten late changes that still published augmented (1,1), eligible True / standalone one VERIFIED.
WHAT. `HealthWatch` wraps the supplier the consumer hands to the real path, RECORDS the actual `decide` arguments, and `recheck()` repeats exactly that decision at every effect instant (prepared put, commit put, prepared retry). The block rule is the Tracker composition's own: `BLOCK_PROVEN_DEPENDENCY` or any `REFUSE_*` is a hold, an unreadable supply is a hold, and a changed allowed answer is a hold. `current()` is the same decision reported apart from history (a committed record stays HISTORICAL success; its CURRENT eligibility turns false).
LIMIT (named). The supply is a SIM input (`HS_SYNTHETIC_INPUT`); this is not a governed Health source and appoints none. Health V3 history of bindings is untouched: nothing is rewritten, no global quarantine, an unrelated subject stays usable."""
from ..errors import Refusal

def _blocked(use): return use == "BLOCK_PROVEN_DEPENDENCY" or str(use).startswith("REFUSE_")

class HealthWatch:
    def __init__(self, supplier, prefix): self._s = supplier; self.args = None; self.first = None; self._p = prefix
    def decide(self, *a):
        self.args = a; r = self._s.decide(*a); self.first = r[0]; return r
    def _again(self):
        if self.args is None: raise Refusal("health", code=self._p + "_HEALTH_NEVER_DECIDED_HELD")
        try: return self._s.decide(*self.args)[0]
        except Exception as e: raise Refusal("health", code=self._p + "_HEALTH_UNREADABLE_AT_THE_EFFECT_HELD") from e
    def recheck(self):
        """the decision of the SAME call repeated NOW; any block, refusal, unreadable supply or changed answer is a typed hold with zero writes"""
        use = self._again()
        if _blocked(use): raise Refusal("health", code=self._p + "_HEALTH_" + str(use) + "_AT_THE_EFFECT_HELD")
        if self.first is not None and use != self.first: raise Refusal("health", code=self._p + "_HEALTH_DECISION_CHANGED_BEFORE_THE_EFFECT_HELD")
    def current(self):
        """-> "ELIGIBLE" | "HELD:<reason>" (a pure read, never raises)"""
        try: self.recheck(); return "ELIGIBLE"
        except Refusal as e: return "HELD:" + e.code

def failed_gate(failed, entry, kinds, prefix, closure=None):
    """R109 (04/13; SIM injection): ONE shared failed-subject source is asked, through the SAME real Health impact supplier, for EACH consumer leg that is about to be used. A blocking, refusing or unreadable answer is a typed hold BEFORE any final, delivery, receipt or use; an unrelated subject passes. This is a SIM port (`HS_SYNTHETIC_INPUT`); Health owns incident disposition and no escalation owner is appointed here."""
    from ..tracker.health_wiring import make_supplier as HS
    from ..shared import consumer_lanes as LN
    for k in kinds:
        dsid = "%s-%s" % (prefix, k)
        use, _imp = HS({dsid: LN.ConsumerManifest(dsid, k, (entry.feature_id,))}, (closure if closure is not None else {entry.feature_id: ()}), failed, ()).decide(dsid, k, entry)
        if _blocked(use): raise Refusal(k, code="%s_FAILED_SUBJECT_%s_BEFORE_USE_HELD" % (prefix, use))

