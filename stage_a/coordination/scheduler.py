"""Bounded, deterministic replay scheduling (Q16 boundary). Correlated replay of many namespaces cannot starve
others and cannot exceed the declared budget; exceeding it is a refusal, not a silent truncation."""
from ..errors import Refusal

class ReplayScheduler:
    def __init__(self, max_total: int, max_batch: int):
        if max_total < 1 or max_batch < 1:
            raise Refusal("budgets must be >=1", code="BAD_BUDGET")
        self.max_total, self.max_batch = max_total, max_batch

    def plan(self, pending: dict):
        """pending: namespace -> list of work items. Returns batches, round-robin over sorted namespaces."""
        total = sum(len(v) for v in pending.values())
        if total > self.max_total:
            raise Refusal("%d > %d" % (total, self.max_total), code="REPLAY_BUDGET_EXCEEDED")
        queues = {ns: list(items) for ns, items in sorted(pending.items())}
        batches, cur = [], []
        while any(queues.values()):
            for ns in sorted(queues):
                if queues[ns]:
                    cur.append((ns, queues[ns].pop(0)))
                    if len(cur) == self.max_batch:
                        batches.append(cur); cur = []
        if cur:
            batches.append(cur)
        return batches

    PRIORITY_ORDER = ("P0_LIVE_HEAD", "P1_LIVE_CRITICAL", "P2_HISTORICAL_REPLAY")

    def plan_prioritized(self, pending: dict):
        """pending: namespace -> (priority_class, items). Strict class order (Annex V1.2 §D PRIORITY_CLASS), round-robin within a class,
        same budgets. A replay storm (P2) can never delay a live head (P0). Unknown class -> Refusal. (Policy hash/ref are scheduling
        EVIDENCE and do not alter feature identity; they are not modelled here.)"""
        by = {c: {} for c in self.PRIORITY_ORDER}
        for ns, (cls, items) in pending.items():
            if cls not in by:
                raise Refusal(str(cls), code="UNKNOWN_PRIORITY_CLASS")
            by[cls][ns] = items
        if sum(len(i) for _, i in pending.values()) > self.max_total:
            raise Refusal("budget", code="REPLAY_BUDGET_EXCEEDED")
        flat = []
        for c in self.PRIORITY_ORDER:
            for b in self.plan(by[c]) if by[c] else []:
                flat.extend(b)
        return [flat[i:i + self.max_batch] for i in range(0, len(flat), self.max_batch)]


class SubjectPlanner:
    """R56 OPTIONAL SUPPLIED selection port for a maintenance pass: orders the due/event work by `ReplayScheduler.plan_prioritized` (strict P0->P1->P2, per-call round-robin over supplied FAMILY groups, aggregate ceiling = the scheduler's `max_total`).
    `metadata_of(subject) -> (priority_class, family)` is SUPPLIED from admitted manifest/resource metadata / policy readback; nothing is invented here: a missing/malformed/raising answer is HELD (Refusal, before any effect), an unknown class is refused by `plan_prioritized`.
    ADDED generic (opt-in `PolicyBinding`): opaque supplied-ref equality of the scheduling-policy REF readback and of per-subject resource_ceiling_ref readback vs admitted. NOT claimed: anti-starvation across calls (BuildPlan 1711), per-family bursts/floors (1714-1715), enforcement of any ceiling VALUE (1713, 1716), or the actual source instances (the real policy ref/value, the typed-manifest/resource-ref adapter that supplies the ports, real metadata): those stay supplier-owned/HELD. This is NOT scheduler qualification."""
    def __init__(self, scheduler, metadata_of, *, policy=None, evidence_sink=None, accounting=None):
        if not isinstance(scheduler, ReplayScheduler) or not callable(metadata_of) or not (policy is None or isinstance(policy, PolicyBinding)) or not (evidence_sink is None or callable(evidence_sink)) or not (accounting is None or isinstance(accounting, ResourceAccounting)): raise Refusal("scheduler", code="SCHEDULER_PLANNER_CONFIG_INVALID")
        self._acc = accounting; self._s, self._m, self._pol, self._sink = scheduler, metadata_of, policy, evidence_sink       # evidence_sink: OPTIONAL SUPPLIED recorder of the scheduling EVIDENCE (Parent p84: policy identity + the policy observation used are recorded in runtime/Health evidence); where it writes is the caller's

    def __call__(self, work: dict):
        observed = None if self._pol is None else self._pol.check(sorted(work))            # OPTIONAL opted-in policy/ref binding, BEFORE any planning output and so before any Core/B0 effect
        pending = {}
        for sub in sorted(work):
            try: md = self._m(sub)
            except Refusal: raise
            except Exception: raise Refusal(str(sub), code="SCHEDULER_METADATA_RAISED")
            if md is None: raise Refusal(str(sub), code="SCHEDULER_METADATA_HELD")
            if not (isinstance(md, tuple) and len(md) == 2 and isinstance(md[0], str) and isinstance(md[1], str) and md[1]): raise Refusal(str(sub), code="SCHEDULER_METADATA_MALFORMED")
            cls, fam = md; pending.setdefault((fam, cls), (cls, []))                # R56: the namespace key is the (family, class) TUPLE, so the supplied family is retained exactly (no delimiter encoding/decoding of an opaque name)
            pending[(fam, cls)][1].append(sub)
        if self._acc is not None: self._acc.check(work, {sub: k[0] for k, (_c, subs) in pending.items() for sub in subs})      # OPTIONAL supplied accounting, BEFORE any planning output / Core effect
        order = [sub for batch in self._s.plan_prioritized(pending) for _ns, sub in batch]
        if self._sink is not None:                                   # evidence is recorded ONLY for a fully validated plan; a sink that cannot record refuses BEFORE any Core effect (never a silently unrecorded authority-bearing schedule)
            cf = {sub: (cls, k[0]) for k, (cls, subs) in pending.items() for sub in subs}
            try: self._sink({"policy_ref_observed": observed, "policy_binding_supplied": self._pol is not None, "order": [(sub, cf[sub][0], cf[sub][1]) for sub in order]})
            except Exception: raise Refusal("sink", code="SCHEDULER_EVIDENCE_SINK_RAISED")
        return order


def _opaque_ref(v, who, held, bad):
    if v is None: raise Refusal(who, code=held)
    if type(v) is not str or not v: raise Refusal(who, code=bad)
    return v

class PolicyBinding:
    """R56 OPTIONAL SUPPLIED binding of a planner to the frozen scheduling-policy REF (BuildPlan 1704/1706). EVERYTHING is supplied: `expected_policy_ref` (the admitted QUANT_EXECUTION_SCHEDULING_POLICY_REF identity), `policy_readback()` (the owning registry's readback of the CURRENT policy ref), and per subject `admitted_ceiling_ref_of(sub)` (the admitted
    manifest's resource_ceiling_ref) and `readback_ceiling_ref_of(sub)` (the stored/typed-manifest readback of the same ref). Refs are OPAQUE strings compared by exact equality only; nothing is parsed, defaulted or invented (no thresholds, no new norm fields, no codec, no addition to feature identity). Each port is read ONCE per plan call (no re-read between check and use).
    Missing (None) = HELD; non-str/empty = MALFORMED; raising = RAISED; policy readback != expected = POLICY_DRIFT; a subject's readback ceiling ref != its admitted one = CEILING_REF_DRIFT. NOT claimed: enforcement of any ceiling VALUE, anti-starvation, bursts/floors (values stay source-owned)."""
    def __init__(self, *, expected_policy_ref, policy_readback, admitted_ceiling_ref_of, readback_ceiling_ref_of):
        if not (type(expected_policy_ref) is str and expected_policy_ref and callable(policy_readback) and callable(admitted_ceiling_ref_of) and callable(readback_ceiling_ref_of)): raise Refusal("policy", code="SCHEDULER_POLICY_CONFIG_INVALID")
        self._e, self._pr, self._a, self._r = expected_policy_ref, policy_readback, admitted_ceiling_ref_of, readback_ceiling_ref_of

    @staticmethod
    def _call(f, *a):
        try: return f(*a)
        except Refusal: raise
        except Exception: raise Refusal("policy port", code="SCHEDULER_POLICY_PORT_RAISED")

    def check(self, subjects):
        got = _opaque_ref(self._call(self._pr), "policy", "SCHEDULER_POLICY_HELD", "SCHEDULER_POLICY_MALFORMED")
        if got != self._e: raise Refusal("policy", code="SCHEDULER_POLICY_DRIFT")
        for sub in subjects:
            a = _opaque_ref(self._call(self._a, sub), str(sub), "SCHEDULER_CEILING_REF_HELD", "SCHEDULER_CEILING_REF_MALFORMED")
            r = _opaque_ref(self._call(self._r, sub), str(sub), "SCHEDULER_CEILING_REF_HELD", "SCHEDULER_CEILING_REF_MALFORMED")
            if a != r: raise Refusal(str(sub), code="SCHEDULER_CEILING_REF_DRIFT")
        return got                                                    # the OBSERVED policy ref (equal to the expected one): scheduling evidence


class ResourceAccounting:
    """R56 OPTIONAL SUPPLIED aggregate-resource accounting for ONE planned pass (BuildPlan s16 'aggregate materializer/verifier/pending/commit ceilings' and 'per-family burst controls'; Parent V1.2 s4 MAX_AGGREGATE_* and MAX_PER_FAMILY_BURST).
    EVERYTHING is supplied by the caller from the (source-owned, HELD) QUANT_EXECUTION_SCHEDULING_POLICY instance: `ceilings` {the four MAX_AGGREGATE_* names -> non-negative int}, `in_use()` the current usage readback (same four names), `demand_of(work)` this pass's demand (same four names), optional `max_per_family_burst` (positive int).
    Units are whatever the supplied policy uses; only SAME-KEY integers are compared (in_use + demand <= ceiling); no value, unit, default, scaling or algorithm is invented. Missing (None) = HELD; malformed = MALFORMED; raising = RAISED; exceeding = SCHEDULER_AGGREGATE_CEILING_EXCEEDED:<name> / SCHEDULER_FAMILY_BURST_EXCEEDED.
    NOT claimed: policy floors/deficits/eligible replay share/anti-starvation grant, canonical tie-breakers, ceiling values, or that these four names are the only resources; usage readback custody is not established."""
    RESOURCES = ("MAX_AGGREGATE_MATERIALIZER_WORKERS", "MAX_AGGREGATE_VERIFIER_WORKERS", "MAX_AGGREGATE_PENDING_ROWS", "MAX_AGGREGATE_CANONICAL_COMMIT_QUEUE")
    @staticmethod
    def _ints(d, who, held, bad):
        if d is None: raise Refusal(who, code=held)
        if not (type(d) is dict and set(d) == set(ResourceAccounting.RESOURCES) and all(type(v) is int and v >= 0 for v in d.values())): raise Refusal(who, code=bad)
        return dict(d)
    def __init__(self, *, ceilings, in_use, demand_of, max_per_family_burst=None):
        if not (callable(in_use) and callable(demand_of) and (max_per_family_burst is None or (type(max_per_family_burst) is int and max_per_family_burst >= 1))): raise Refusal("accounting", code="SCHEDULER_ACCOUNTING_CONFIG_INVALID")
        self._c = self._ints(ceilings, "ceilings", "SCHEDULER_ACCOUNTING_CONFIG_INVALID", "SCHEDULER_ACCOUNTING_CONFIG_INVALID"); self._u, self._d, self._b = in_use, demand_of, max_per_family_burst
    @staticmethod
    def _call(f, *a):
        try: return f(*a)
        except Refusal: raise
        except Exception: raise Refusal("accounting port", code="SCHEDULER_ACCOUNTING_PORT_RAISED")
    def check(self, work, family_of):
        use = self._ints(self._call(self._u), "in_use", "SCHEDULER_ACCOUNTING_IN_USE_HELD", "SCHEDULER_ACCOUNTING_IN_USE_MALFORMED")
        dem = self._ints(self._call(self._d, dict(work) if isinstance(work, dict) else work), "demand", "SCHEDULER_ACCOUNTING_DEMAND_HELD", "SCHEDULER_ACCOUNTING_DEMAND_MALFORMED")
        for r in self.RESOURCES:
            if use[r] + dem[r] > self._c[r]: raise Refusal(r, code="SCHEDULER_AGGREGATE_CEILING_EXCEEDED:" + r)
        if self._b is not None:
            n = {}
            for sub, fam in family_of.items(): n[fam] = n.get(fam, 0) + 1
            for fam in sorted(n):
                if n[fam] > self._b: raise Refusal(fam, code="SCHEDULER_FAMILY_BURST_EXCEEDED")
