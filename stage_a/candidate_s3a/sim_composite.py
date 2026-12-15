"""R98 items 13 + 14 (SIM ONLY; CODER_AUTHORED; NOT production; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; no production API, no migration, no exactly-once or durability claim; every value SYNTHETIC).
A COMPOSITE joint-completion record for the connected strict integrated path (FW leg + augmented consume). It replaces the R97 test harness's self-certifying `Connected` (which regenerated its own binding from whatever pair of objects it was given, so a pair from DIFFERENT worlds read COMPLETE_VERIFIED).
* WORLD: the consume must be built over THIS Feed (`c.f is f`); a foreign pairing is refused BEFORE any write and at every bind / seal / read / retry (read returns a typed INCONSISTENT, never COMPLETE). The binding is never silently regenerated on replay: sealing twice must produce the identical record or the second is held.
* RECORD: the exact run (FW op + receipts + finals + plan progress), the augmented identity + commit + prepared digests, the strict-request facts (provider strict, ancestry binding, readback digest), and the TRUSTED HISTORY by semantic key: every required key of the bound roles by content digest, plus the rows / core heads and journals with validated SUCCESSOR continuity (a legitimate cold reopen advances head epochs and appends one core journal entry; nothing else may change).
* EVIDENCE: persisted in an ISOLATED SIM object store (put-if-absent, never overwritten) and pinned by an INDEPENDENT `CompositeAnchor` that the caller carries OUTSIDE the world. `verify_cold` rebuilds everything from bytes (images + anchors JSON + evidence bytes + anchor) with no live object and no copied record.
* `read` NEVER raises on a partial loss: a typed INCOMPLETE / INCONSISTENT with the failing roles/keys. FW-only and local augmented success are reported as separate TIERS and never as joint completion or current-use permission."""
import copy, hashlib, json
from stage_a.errors import Refusal
from ..storage.object_store import InMemoryObjectStore
from . import sim_integrated as SI, sim_numeric as NUM
LABEL = "COMPOSITE_SYNTHETIC_UNQUALIFIED"
PFX = "SIMULATION/composite/"
BOUND = ("issuer", "audit", "derived", "ledger", "outcomes", "authority")      # byte-bound whole roles
SUCC = ("rows", "core")      # bound key by key; heads and the core journal tail may legitimately move forward on a cold reopen
def _d(o): return hashlib.sha256(json.dumps(o, sort_keys=True, separators=(",", ":"), default=repr).encode("utf-8")).hexdigest()
def _h(b): return hashlib.sha256(b if isinstance(b, bytes) else str(b).encode("utf-8")).hexdigest()
def _held(code, what=""): raise Refusal(str(what), code="SIM_COMPOSITE_" + code + "_HELD")
class CompositeAnchor:
    """the INDEPENDENT carried pin of one composite: run id, the evidence key and the record digest. Carried by the caller outside the world, the images and the evidence store."""
    def __init__(self, run_id, key, digest): self.run_id, self.key, self.digest = run_id, key, digest
    def to_json(self): return json.dumps({"run_id": self.run_id, "key": self.key, "digest": self.digest}, sort_keys=True)
    @classmethod
    def from_json(cls, s): d = json.loads(s); return cls(d["run_id"], d["key"], d["digest"])
def _split(images):
    """-> (role digests, successor-role statics, heads, core journal seqs) of an image set"""
    out = {"bound": {}, "static": {}, "heads": {}}
    for r in BOUND: out["bound"][r] = {k: _h(v) for k, v in sorted(images[r].items())}
    for r in SUCC:
        out["static"][r] = {k: _h(v) for k, v in sorted(images[r].items()) if not k.startswith("SIMULATION/head/")}
        hd = {}
        for k, v in sorted(images[r].items()):
            if k.startswith("SIMULATION/head/"):
                try: j = json.loads(v); hd[k] = {"epoch": j["epoch"], "hash": j["hash"], "seq": j["seq"]}
                except Exception: hd[k] = None
        out["heads"][r] = hd
    return out
def _facts(f, c):
    """the run's own facts, read-only. A raise here is a typed problem at the caller, never an uncaught error"""
    fr = f.read(); ident = c.identity(c._issued()); com = c._load(c._k(ident[0], "commit")); pre = c._load(c._k(ident[0], "prepared")); req = (pre or {}).get("request", {})
    fl = fr["fields"]; num, _p = numeric_leg(f.images())
    return {"numeric": num, "fw_status": fr["status"], "fw_op": fl.get("op"), "fw_finals": fl.get("finals"), "fw_plan_progress": fl.get("plan_progress"), "fw_authority_at_plan": fl.get("authority_at_plan"), "augmented_identity": ident[0], "commit": None if com is None else _d(com), "prepared": None if pre is None else _d(pre),
            "strict": req.get("provider_strict") is True, "ancestry": req.get("ancestry"), "readback_digest": req.get("readback_digest"), "governed_ext": req.get("governed_ext"), "ml_local": c.read()["status"], "effects": list(c.effects())}
def numeric_leg(images):
    """R98 item 8 wired into the connected path: the SUCCESSFUL VALUES of every materialised program (the artifacts in the rows role) over the series the stored values were BOUND to, on every producer path against the independent reference. FAIL-CLOSED: no artifact, a binding that is not the series, a mismatch or no oracle is a hold. -> {feature_id: [status, prefix]}, problems"""
    from .sim_fixtures.fx_r37_stored_values import SER, H
    out, P = {}, []
    arts = {k: v for k, v in images["rows"].items() if k.startswith("SIMULATION/artifact/")}
    if not arts: return out, ["NUMERIC_NO_PROGRAM_ARTIFACT"]
    for k, v in sorted(arts.items()):
        try: mf = json.loads(v); r = NUM.check(mf, {"close": list(SER)}); out[mf["feature_id"]] = [r["status"], r["prefix"]]
        except Exception as e: out[k] = ["NUMERIC_UNCHECKED:" + type(e).__name__, 0]
        if out.get(mf.get("feature_id") if isinstance(mf, dict) else k, [""])[0] != NUM.VERIFIED: P.append("NUMERIC_NOT_VERIFIED:" + str(list(out)[-1]))
    for k, v in images["rows"].items():
        if k.startswith("SIMULATION/candidate/stored-values/"):
            try: bound = json.loads(v)["bindings"]["close"]["hash"]
            except Exception: bound = None
            if bound != H(SER): P.append("NUMERIC_SERIES_NOT_THE_BOUND_ONE")
    return out, sorted(set(P))
def world_problems(f, c):
    P = []
    if getattr(c, "f", None) is not f: P.append("CONSUME_NOT_BUILT_OVER_THIS_FEED")
    return P
def _check(f, c, rec, images):
    """verify a record against the current world; -> (missing, problems). Pure reads."""
    miss, prob = [], []
    P = world_problems(f, c)
    if P: return miss, P
    try: now = _facts(f, c)
    except Exception as e: return ["facts_unreadable:" + type(e).__name__], prob
    if now["fw_status"] != "COMPLETE_VERIFIED": miss.append("feed_history:" + now["fw_status"])
    prob += ["numeric:" + x for x in numeric_leg(images)[1]]      # fail-closed: the numeric success is re-verified on EVERY read
    if now["ml_local"] != "VERIFIED" or now["effects"] != [1, 1]: miss.append("augmented_ml_consumer:" + now["ml_local"])
    if now["commit"] is not None and not now["strict"]: prob.append("request_not_strict")
    if now["commit"] is not None and now["ancestry"] is None: prob.append("request_without_ancestry")
    for k in ("numeric", "fw_op", "fw_finals", "fw_plan_progress", "fw_authority_at_plan", "augmented_identity", "commit", "prepared", "strict", "ancestry", "readback_digest", "governed_ext", "effects"):
        if rec["facts"].get(k) != now.get(k): prob.append("facts_differ:" + k)
    cur = _split(images); want = rec["history"]
    for r in BOUND:
        a, b = want["bound"][r], cur["bound"][r]
        for k in sorted(set(a) - set(b)): miss.append("lost:%s:%s" % (r, k))
        for k in sorted(set(b) - set(a)): prob.append("unexpected_key:%s:%s" % (r, k))
        for k in sorted(set(a) & set(b)):
            if a[k] != b[k]: prob.append("changed:%s:%s" % (r, k))
    for r in SUCC:
        a, b = want["static"][r], cur["static"][r]
        for k in sorted(set(a) - set(b)): miss.append("lost:%s:%s" % (r, k))
        for k in sorted(set(a) & set(b)):
            if a[k] != b[k]: prob.append("changed:%s:%s" % (r, k))
        extra = sorted(set(b) - set(a)); wh = want["heads"][r]; ch = cur["heads"][r]
        for k in sorted(set(wh) - set(ch)): miss.append("lost_head:%s:%s" % (r, k))
        for k in sorted(set(ch) - set(wh)): prob.append("unexpected_head:%s:%s" % (r, k))
        for k in sorted(set(wh) & set(ch)):
            w, h = wh[k], ch[k]
            if w is None or h is None: prob.append("head_malformed:%s:%s" % (r, k)); continue
            if h["seq"] < w["seq"] or h["epoch"] < w["epoch"]: prob.append("head_rolled_back:%s:%s" % (r, k)); continue
            if h["seq"] == w["seq"] and h["hash"] != w["hash"]: prob.append("head_hash_changed:%s:%s" % (r, k)); continue
            jp = "SIMULATION/journal/" + k[len("SIMULATION/head/"):] + "/%020d/" % h["seq"]
            if not any(x.startswith(jp) and x.endswith(h["hash"]) for x in images[r]): prob.append("head_tail_journal_missing:%s:%s" % (r, k))
            new = [x for x in extra if x.startswith("SIMULATION/journal/" + k[len("SIMULATION/head/"):] + "/")]
            ok = {x for x in new if w["seq"] < int(x.rsplit("/", 2)[-2]) <= h["seq"]}
            if len(ok) != h["seq"] - w["seq"]: prob.append("successor_continuity:%s:%s" % (r, k))
            extra = [x for x in extra if x not in ok]
        for k in extra: prob.append("unexpected_key:%s:%s" % (r, k))
    return miss, prob
class Composite:
    def __init__(self, f, c, ledger, version, ancestry_source, evidence=None):
        P = world_problems(f, c)
        if P: _held("CROSS_WORLD", ",".join(P))
        self.f, self.c, self.ledger, self.ver, self.src = f, c, ledger, version, ancestry_source; self.evidence = evidence if evidence is not None else InMemoryObjectStore()
        from . import sim_provider as PV
        self.entry = SI.StrictIntegrated(c, ledger, PV.Anchor.of(ledger, version), ancestry_source)
    def _world(self):
        P = world_problems(self.f, self.c)
        if P: _held("CROSS_WORLD", ",".join(P))
    def run(self, **k):
        """the strict integrated augmented leg over the already-run Feed, then SEAL. A replay re-seals the IDENTICAL record or is held (never silently rebound)."""
        self._world(); z = self.entry.run(**k); self.seal(); return z
    def _key(self, facts): return PFX + _d({"op": facts["fw_op"], "identity": facts["augmented_identity"]})
    def seal(self):
        self._world(); facts = _facts(self.f, self.c)
        if facts["fw_status"] != "COMPLETE_VERIFIED" or facts["ml_local"] != "VERIFIED" or facts["effects"] != [1, 1] or not facts["strict"] or facts["ancestry"] is None: _held("NOT_SEALABLE", "fw=%s ml=%s effects=%s strict=%s" % (facts["fw_status"], facts["ml_local"], facts["effects"], facts["strict"]))
        nump = numeric_leg(self.f.images())[1]
        if nump: _held("NUMERIC_NOT_VERIFIED", ",".join(nump))      # a numeric success is never credited (and nothing is sealed) unless every program verifies on every path
        rec = {"schema": "sim-composite/1", "label": LABEL, "run_id": _d({"op": facts["fw_op"], "identity": facts["augmented_identity"]}), "facts": facts, "history": _split(self.f.images())}; body = json.dumps(rec, sort_keys=True).encode("utf-8"); key = self._key(facts)
        if not self.evidence.put_if_absent(key, body):
            got = self.evidence.get(key)[0]
            if got != body and not self._same_run(got, rec): _held("REBIND", key)      # an existing record of this run differs: never overwritten, never silently rebound
            body = got
        return CompositeAnchor(rec["run_id"], key, _h(body))
    @staticmethod
    def _same_run(got, rec):
        try: g = json.loads(got)
        except Exception: return False
        return g.get("facts") == rec["facts"] and g.get("run_id") == rec["run_id"] and g.get("history", {}).get("bound") == rec["history"]["bound"]      # a replay or a cold reopen re-seals the same facts; the head epochs of a reopened image are not part of the identity
    def read(self, anchor):
        return read_record(self.f, self.c, self.evidence, anchor, self.current_use)
    def current_use(self): return self.entry.report()["current"]
def read_record(f, c, evidence, anchor, current_use=None):
    """-> {status, missing, problems, label, tiers, current_use}. NEVER raises on a partial loss."""
    miss, prob, tiers = [], [], {}
    prob += world_problems(f, c)      # a foreign pairing is INCONSISTENT whatever evidence is (or is not) carried
    try:
        tiers["fw_only"] = f.read()["status"]
    except Exception as e: tiers["fw_only"] = "RAISED:" + type(e).__name__; miss.append("feed_history:" + tiers["fw_only"])
    try: tiers["augmented_local"] = c.read()["status"]
    except Exception as e: tiers["augmented_local"] = "RAISED:" + type(e).__name__; miss.append("augmented_ml_consumer:" + tiers["augmented_local"])
    rec = None
    if type(anchor) is not CompositeAnchor: miss.append("composite_anchor_not_carried")
    else:
        try: got = evidence.get(anchor.key)
        except Exception: got = None
        if got is None: miss.append("composite_evidence_absent")
        elif _h(got[0]) != anchor.digest: prob.append("composite_evidence_differs_from_the_carried_anchor")
        else:
            try: rec = json.loads(got[0])
            except Exception: prob.append("composite_evidence_unreadable")
            if rec is not None and (rec.get("run_id") != anchor.run_id or rec.get("schema") != "sim-composite/1"): prob.append("composite_run_not_the_anchored_one"); rec = None
    if rec is not None and not world_problems(f, c):
        try: m2, p2 = _check(f, c, rec, f.images()); miss += m2; prob += p2
        except Exception as e: prob.append("check_raised:" + type(e).__name__)
    st = "COMPLETE_VERIFIED" if not miss and not prob else ("INCONSISTENT" if prob else "INCOMPLETE")
    cu = None
    if current_use is not None:
        try: cu = current_use()
        except Exception as e: cu = {"error": type(e).__name__}
    return {"status": st, "missing": miss, "problems": prob, "label": LABEL, "tiers": tiers, "current_use": cu}
def carry(f, evidence, anchor):
    """the externally carried bytes of one composite (what survives a process boundary): images, anchors JSON, evidence bytes, the anchor JSON"""
    return {"images": {r: {k: v.hex() for k, v in im.items()} for r, im in f.images().items()}, "anchors": f.anchors.to_json(), "evidence": {k: v[0].hex() for k, v in evidence._d.items()}, "anchor": anchor.to_json()}
def verify_cold(carried):
    """fresh-process reconstruction from CARRIED bytes only: no live object, no copied record. -> read_record result"""
    from . import sim_feed as F, sim_ml_composition as M, sim_learned as LN
    images = {r: {k: bytes.fromhex(v) for k, v in im.items()} for r, im in carried["images"].items()}
    try: g = F.Feed.compose(images, LN.AnchorLedger.from_json(carried["anchors"])); c2 = M.SimFwMlConsume(g)
    except Exception as e: return {"status": "INCONSISTENT", "missing": [], "problems": ["reconstruction_refused:" + type(e).__name__], "label": LABEL, "tiers": {}, "current_use": None}      # a partial / foreign image set is a typed refusal, never an uncaught error
    ev = InMemoryObjectStore()
    for k, v in carried["evidence"].items(): ev.put_if_absent(k, bytes.fromhex(v))
    return read_record(g, c2, ev, CompositeAnchor.from_json(carried["anchor"]))
