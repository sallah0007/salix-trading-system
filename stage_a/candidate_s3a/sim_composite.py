"""R98 items 13 + 14 (SIM ONLY; CODER_AUTHORED; NOT production; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; no production API, no migration, no exactly-once or durability claim; every value SYNTHETIC).
A COMPOSITE joint-completion record for the connected strict integrated path (FW leg + augmented consume). It replaces the R97 test harness's self-certifying `Connected` (which regenerated its own binding from whatever pair of objects it was given, so a pair from DIFFERENT worlds read COMPLETE_VERIFIED).
* WORLD: the consume must be built over THIS Feed (`c.f is f`); a foreign pairing is refused BEFORE any write and at every bind / seal / read / retry (read returns a typed INCONSISTENT, never COMPLETE). The binding is never silently regenerated on replay: sealing twice must produce the identical record or the second is held.
* RECORD: the exact run (FW op + receipts + finals + plan progress), the augmented identity + commit + prepared digests, the strict-request facts (provider strict, ancestry binding, readback digest), and the TRUSTED HISTORY by semantic key: every required key of the bound roles by content digest, plus the rows / core heads and journals with validated SUCCESSOR continuity (a legitimate cold reopen advances head epochs and appends one core journal entry; nothing else may change).
* EVIDENCE: persisted in an ISOLATED SIM object store (put-if-absent, never overwritten) and pinned by an INDEPENDENT `CompositeAnchor` that the caller carries OUTSIDE the world. `verify_cold` rebuilds everything from bytes (images + anchors JSON + evidence bytes + anchor) with no live object and no copied record.
* `read` NEVER raises on a partial loss: a typed INCOMPLETE / INCONSISTENT with the failing roles/keys. FW-only and local augmented success are reported as separate TIERS and never as joint completion or current-use permission."""
# R99 (items 10, 12, 13): (a) the stored values, the accepted set, the Core scope keys and the artifacts are DERIVED independently and compared byte for byte BEFORE the first augmented write and at seal, read, retry and cold read (`sim_stored_values`); (b) the SUCC roles are bound by VERIFIED journal chains (`sim_journal_verify`), not key counts; a re-seal is a verified successor or it is held (the R98 `_same_run` bypass is removed); (c) `verify_cold` / `carry` never raise: every malformed or lost boundary is a typed INCOMPLETE / INCONSISTENT; (d) the run must carry STRICT ENTRY EVIDENCE (`ancestry["integrated"]`, written only by a strict integrated consume) so an older partial `Connected` run can never be sealed; (e) `current_use` applies the same eligibility checks as a run (world, provider, ancestry classification + world + integrated, authority, joint state, stored-value source completeness).
import copy, hashlib, json
from stage_a.errors import Refusal
from ..storage.object_store import InMemoryObjectStore
from . import sim_integrated as SI, sim_numeric as NUM, sim_stored_values as SV, sim_journal_verify as JV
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
    """-> (role digests, successor-role statics, verified chains). Chains are VERIFIED (sim_journal_verify), the recorded form is [(seq, hash, epoch)] and the head epoch per namespace."""
    out = {"bound": {}, "static": {}, "chains": {}}
    for r in BOUND: out["bound"][r] = {k: _h(v) for k, v in sorted(images[r].items())}
    for r in SUCC:
        out["static"][r] = {k: _h(v) for k, v in sorted(images[r].items()) if not k.startswith(JV.HEAD) and not k.startswith(JV.JOURNAL)}
        ch, _p = JV.verify_image(images[r]); out["chains"][r] = {ns: {"chain": [list(x) for x in c], "epoch": JV.head_epoch(images[r], ns)} for ns, c in sorted(ch.items())}
    return out
def journal_problems(images):
    """R100 item 15: the verification problems of EVERY successor-role journal (canonical bytes, the full sequence from 1 to the head, epoch continuity, branch / beyond-head / missing-record orphans and gaps). `_split` used to DISCARD these (it recorded whatever verified prefix survived), so a seal over a corrupt journal recorded the corruption as history. Pure; never raises."""
    P = []
    for r in SUCC:
        try: P += ["%s:%s" % (r, x) for x in JV.verify_image(images[r])[1]]
        except Exception as e: P.append("%s:verify_raised:%s" % (r, type(e).__name__))
    return sorted(set(P))
def _source(source): return source if source is not None else SV.default_source()
def _facts(f, c, source=None):
    """the run's own facts, read-only. A raise here is a typed problem at the caller, never an uncaught error"""
    fr = f.read(); ident = c.identity(c._issued()); com = c._load(c._k(ident[0], "commit")); pre = c._load(c._k(ident[0], "prepared")); req = (pre or {}).get("request", {})
    fl = fr["fields"]; num, _p = numeric_leg(f.images(), source); plan, _sp = SV.derive(f.images(), _source(source))
    return {"numeric": num, "stored_values": SV.digest(plan), "fw_status": fr["status"], "fw_op": fl.get("op"), "fw_finals": fl.get("finals"), "fw_plan_progress": fl.get("plan_progress"), "fw_authority_at_plan": fl.get("authority_at_plan"), "augmented_identity": ident[0], "commit": None if com is None else _d(com), "prepared": None if pre is None else _d(pre),
            "strict": req.get("provider_strict") is True, "ancestry": req.get("ancestry"), "readback_digest": req.get("readback_digest"), "governed_ext": req.get("governed_ext"), "ml_local": c.read()["status"], "effects": list(c.effects())}
def numeric_leg(images, source=None):
    """R98 item 8 wired into the connected path, R99: the SUCCESSFUL VALUES of every materialised program, taken from the INDEPENDENTLY DERIVED plan (never from whatever artifact bytes happen to survive), over the supplied source series on every producer path against the independent reference. FAIL-CLOSED: no derivable program, any derivation problem, a mismatch or no oracle is a hold. -> {feature_id: [status, prefix]}, problems"""
    series, _h0, _sp0 = SV.validate_source(source); out, P = {}, []
    if _sp0: return {}, ["source:" + x for x in _sp0]      # R100 item 12: a malformed or self-inconsistent supplied source is a typed problem, never an unpack error
    plan, sp = SV.derive(images, _source(source)); P += ["stored_values:" + x for x in sp]
    if not plan: return out, sorted(set(P + ["NUMERIC_NO_PROGRAM_ARTIFACT"]))
    for mh, p in sorted(plan.items()):
        mf = p["manifest"]; name = mf.get("feature_id", mh) if type(mf) is dict else mh
        try: r = NUM.check(mf, series); out[name] = [r["status"], r["prefix"]]
        except Exception as e: out[name] = ["NUMERIC_UNCHECKED:" + type(e).__name__, 0]
        if out[name][0] != NUM.VERIFIED: P.append("NUMERIC_NOT_VERIFIED:" + str(name))
    return out, sorted(set(P))
def world_problems(f, c):
    P = []
    if getattr(c, "f", None) is not f: P.append("CONSUME_NOT_BUILT_OVER_THIS_FEED")
    return P
REOPEN_KINDS = {"rows": frozenset(), "core": frozenset({"SNAPSHOT_RESOLVED"})}      # R100 item 15: the kind a legitimate reopen appends (read from a legitimate cold reopen of this SIM world; no governed source is cited)
REOPEN_WRITER = "reopen"      # R101 item 34: the writer id of the cold reopen (sim_feed.compose)
REOPEN_ADDS = {"rows": 0, "core": 1}      # a legitimate cold reopen advances every head epoch of a role by the number of reopens and appends AT MOST this many records per reopen to a namespace of that role (rows: none; core: one)
def _reopen_semantics(role, ns, sq, hh, images_role, chain):
    """R101 item 34: the SEMANTICS of a legitimate cold-reopen `SNAPSHOT_RESOLVED` record, checked against an INDEPENDENT expectation from the chain itself. A reopen re-resolves the SAME sealed snapshot, so its body (query_asof, entries with their selected-member hashes and vintages, base_seal_hash, resolved_manifest_hash, state) must equal, byte for byte, the body of the most recent EARLIER `SNAPSHOT_RESOLVED` record of the same namespace (the original resolution, inside the verified prefix), and its writer must be the declared reopen writer. R100 verified only the hash chain and the KIND: a record whose body had been changed and RE-HASHED (query_asof 28 -> 29, a missing availability, a changed base seal or manifest hash, another writer) was accepted warm, cold and on re-seal.
    LIMIT (named): `seq`, `prev_hash`, `epoch` and `record_hash` are bound by the chain verification, not here; a first resolution with no earlier `SNAPSHOT_RESOLVED` to compare is not a reopen and is held (the independent expectation does not exist). No governed source for the reopen contents is appointed: this is a SIM expectation."""
    def load(seq, h):
        try: return json.loads(images_role[JV.JOURNAL + ns + "/%020d/%s" % (seq, h)].decode("ascii"))
        except Exception: return None
    me = load(sq, hh)
    if me is None: return ["reopen_record_unreadable:%s:%s:%d" % (role, ns, sq)]
    prev = None
    for q, h, _e in chain:
        if q >= sq: break
        r = load(q, h)
        if r is not None and r.get("kind") == "SNAPSHOT_RESOLVED": prev = r
    out = []
    if prev is None: return ["reopen_snapshot_without_an_original_resolution:%s:%s:%d" % (role, ns, sq)]
    if me.get("body_json") != prev.get("body_json"): out.append("reopen_snapshot_body_differs_from_the_original_resolution:%s:%s:%d" % (role, ns, sq))
    if me.get("writer") != REOPEN_WRITER: out.append("reopen_writer_not_the_declared_one:%s:%s:%d" % (role, ns, sq))
    return out
def chain_transition(role, want, images_role):
    """-> (missing, problems) of the VERIFIED chains of `images_role` against the recorded ones `want` ({ns: {chain, epoch}})"""
    miss, prob = [], []; cur, cp = JV.verify_image(images_role); prob += cp
    for ns in sorted(set(want) - set(cur)): miss.append("lost_chain:%s:%s" % (role, ns))
    for ns in sorted(set(cur) - set(want)): prob.append("unexpected_chain:%s:%s" % (role, ns))
    for ns in sorted(set(want) & set(cur)):
        old = [tuple(x) for x in want[ns]["chain"]]; new = cur[ns]; ne = JV.head_epoch(images_role, ns)
        P = JV.successor(old, want[ns]["epoch"], new, ne)
        prob += ["%s:%s:%s" % (x, role, ns) for x in P]
        if not P:
            reopens = ne - want[ns]["epoch"]; added = len(new) - len(old)
            if added > REOPEN_ADDS[role] * reopens: prob.append("chain_grew_beyond_the_legitimate_reopen:%s:%s" % (role, ns))
            for sq, hh, _e in new[len(old):]:      # R100 item 15: an added record must also be of the KIND a legitimate reopen appends (observed: the Core `SNAPSHOT_RESOLVED` re-resolution); a valid-looking forged successor of any other kind is refused
                try: kind = json.loads(images_role[JV.JOURNAL + ns + "/%020d/%s" % (sq, hh)].decode("ascii"))["kind"]
                except Exception: kind = None
                if kind not in REOPEN_KINDS[role]: prob.append("added_record_kind_not_a_reopen:%s:%s:%d" % (role, ns, sq))
                elif kind == "SNAPSHOT_RESOLVED": prob += _reopen_semantics(role, ns, sq, hh, images_role, new)
    return miss, prob
def _check(f, c, rec, images, source=None):
    """verify a record against the current world; -> (missing, problems). Pure reads."""
    miss, prob = [], []
    P = world_problems(f, c)
    if P: return miss, P
    try: now = _facts(f, c, source)
    except Exception as e: return ["facts_unreadable:" + type(e).__name__], prob
    if now["fw_status"] != "COMPLETE_VERIFIED": miss.append("feed_history:" + now["fw_status"])
    prob += ["numeric:" + x for x in numeric_leg(images, source)[1]]      # fail-closed: the numeric success AND the independently derived stored values are re-verified on EVERY read
    if now["ml_local"] != "VERIFIED" or now["effects"] != [1, 1]: miss.append("augmented_ml_consumer:" + now["ml_local"])
    if now["commit"] is not None and not now["strict"]: prob.append("request_not_strict")
    if now["commit"] is not None and now["ancestry"] is None: prob.append("request_without_ancestry")
    if now["commit"] is not None and not _strict_entry_evidence(now["ancestry"]): prob.append("no_strict_entry_evidence")
    for k in ("numeric", "stored_values", "fw_op", "fw_finals", "fw_plan_progress", "fw_authority_at_plan", "augmented_identity", "commit", "prepared", "strict", "ancestry", "readback_digest", "governed_ext", "effects"):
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
        for k in sorted(set(b) - set(a)): prob.append("unexpected_key:%s:%s" % (r, k))
        for k in sorted(set(a) & set(b)):
            if a[k] != b[k]: prob.append("changed:%s:%s" % (r, k))
        m2, p2 = chain_transition(r, want["chains"][r], images[r]); miss += m2; prob += p2
    return miss, prob
def _strict_entry_evidence(anc):
    """R99 item 12 / R100 item 14: see `sim_ancestry.strict_evidence_ok` (shared with the standalone strict reader)"""
    from . import sim_ancestry as AN
    return AN.strict_evidence_ok(anc)
class Composite:
    def __init__(self, f, c, ledger, version, ancestry_source, evidence=None, source=None, pin=None):
        P = world_problems(f, c)
        if P: _held("CROSS_WORLD", ",".join(P))
        self.f, self.c, self.ledger, self.ver, self.src = f, c, ledger, version, ancestry_source; self.pin = pin; self.evidence = evidence if evidence is not None else InMemoryObjectStore(); self.source = source
        from . import sim_provider as PV
        self.entry = SI.StrictIntegrated(c, ledger, PV.Anchor.of(ledger, version), ancestry_source)
    def _world(self):
        P = world_problems(self.f, self.c)
        if P: _held("CROSS_WORLD", ",".join(P))
    def _preflight(self):
        """R99 item 10: BEFORE the first augmented write the independently derived stored values, accepted set, Core scope keys and artifacts must be exactly right. A defect is a hold with zero augmented writes (never blessed at the first seal)."""
        jp = journal_problems(self.f.images())
        if jp: _held("JOURNAL_NOT_VERIFIED", ",".join(jp)[:300])      # R100 item 15: BEFORE the first effect
        self._recorded_check()
        num = numeric_leg(self.f.images(), self.source)[1]
        if num: _held("STORED_VALUES_NOT_VERIFIED", ",".join(num)[:300])
        plan, prob = SV.derive(self.f.images(), self.source); self._bound = SV.digest(plan) if not prob else None
        if self._bound is None: _held("STORED_VALUES_NOT_VERIFIED", ",".join(prob)[:300])
    def _recorded_check(self):
        """R100 item 15: when this run already has a sealed record (a replay / recovery), the CURRENT journals must be a verified successor of the EXACT recorded prefix (no orphan, gap, rollback or forged successor) and the stored evidence must still be the ORIGINAL pinned bytes (when a pin was carried): checked BEFORE any effect and again at seal/read."""
        fr = self.f.read(); ident = self.c.identity(self.c._issued()); key = self._key({"fw_op": fr["fields"].get("op"), "augmented_identity": ident[0]}); got = self.evidence.get(key)
        if self.pin is not None and (got is None or _h(got[0]) != self.pin.digest or self.pin.key != key): _held("EVIDENCE_DIFFERS_FROM_THE_ORIGINAL_PIN", key)
        if got is None: return
        try: rec = json.loads(got[0]); want = rec["history"]["chains"]; assert type(want) is dict
        except Exception: _held("RECORDED_EVIDENCE_UNREADABLE", key)
        for r in SUCC:
            m, p = chain_transition(r, want.get(r, {}), self.f.images()[r])
            if m or p: _held("JOURNAL_NOT_THE_RECORDED_PREFIX", ",".join(m + p)[:300])
    def _binding_check(self):
        """R100 item 11: the EXACT validated snapshot is re-derived and compared at EVERY augmented effect instant (before the prepared put and before the commit put, inside the consumer's effect guard): a changed, lost or substituted stored-value set holds BEFORE the write that would expose a commit."""
        plan, prob = SV.derive(self.f.images(), self.source)
        if prob or SV.digest(plan) != getattr(self, "_bound", None): raise Refusal("composite", code="SIM_COMPOSITE_BOUND_SNAPSHOT_CHANGED_BEFORE_THE_EFFECT_HELD:" + ",".join(prob)[:120])
    def run(self, **k):
        """the strict integrated augmented leg over the already-run Feed, then SEAL. A replay re-seals a verified successor of the IDENTICAL record or is held (never silently rebound)."""
        self._world()
        if getattr(self.c, "connected", False) and self.f.current_recovery() != "ELIGIBLE": _held("CONNECTED_RECOVERY_NOT_CURRENT", self.f.current_recovery()[:200])      # R105 item 2: no connected run starts on a recovery basis that is not current (revoked / unbound witness): nothing is written
        self._preflight(); cons = getattr(self.entry, "c", None); prev = getattr(cons, "_effect_binding", None)
        if cons is not None: cons._effect_binding = self._binding_check      # R100: bound through each write
        try: z = self.entry.run(**k)
        finally:
            if cons is not None: cons._effect_binding = prev
        self.seal(); return z
    def _key(self, facts): return PFX + _d({"op": facts["fw_op"], "identity": facts["augmented_identity"]})
    def seal(self):
        self._world()
        if getattr(self.c, "connected", False) and self.f.current_recovery() != "ELIGIBLE": _held("CONNECTED_RECOVERY_NOT_CURRENT", self.f.current_recovery()[:200])      # R105 item 2: the seal is an effect too: a witness revoked after the consume writes (after_consume / after_commit) seals nothing
        facts = _facts(self.f, self.c, self.source)
        if facts["fw_status"] != "COMPLETE_VERIFIED" or facts["ml_local"] != "VERIFIED" or facts["effects"] != [1, 1] or not facts["strict"] or facts["ancestry"] is None: _held("NOT_SEALABLE", "fw=%s ml=%s effects=%s strict=%s" % (facts["fw_status"], facts["ml_local"], facts["effects"], facts["strict"]))
        if not _strict_entry_evidence(facts["ancestry"]): _held("NOT_SEALABLE", "no strict entry evidence: the run was not made by a strict integrated consume")
        jp = journal_problems(self.f.images())
        if jp: _held("JOURNAL_NOT_VERIFIED", ",".join(jp)[:300])      # R100 item 15: never record a corrupt journal as history
        nump = numeric_leg(self.f.images(), self.source)[1]
        if nump: _held("NUMERIC_NOT_VERIFIED", ",".join(nump)[:300])      # a numeric success is never credited (and nothing is sealed) unless every program verifies on every path and every stored value equals its independent recomputation
        rec = {"schema": "sim-composite/2", "label": LABEL, "run_id": _d({"op": facts["fw_op"], "identity": facts["augmented_identity"]}), "facts": facts, "history": _split(self.f.images())}; body = json.dumps(rec, sort_keys=True).encode("utf-8"); key = self._key(facts)
        if not self.evidence.put_if_absent(key, body):
            got = self.evidence.get(key)[0]
            if self.pin is not None and (_h(got) != self.pin.digest or self.pin.key != key): _held("EVIDENCE_DIFFERS_FROM_THE_ORIGINAL_PIN", key)      # R100 item 15: the ORIGINAL external pin is compared; a fresh anchor is never minted over changed evidence
            if got != body and not self._verified_successor(got, rec): _held("REBIND", key)      # an existing record of this run differs and is not a verified successor: never overwritten, never silently rebound
            body = got
        return CompositeAnchor(rec["run_id"], key, _h(body))
    def _verified_successor(self, got, rec):
        """R99 item 13 (replaces the R98 `_same_run`): an existing record is kept only if (a) it is the same run with the same facts and the same byte-bound roles AND (b) every recorded chain is a VERIFIED prefix of the current one with only a legitimate reopen added. No other difference is tolerated."""
        try: g = json.loads(got)
        except Exception: return False
        if set(g) != set(rec) or set(g.get("history", {})) != set(rec["history"]) or g.get("label") != rec["label"]: return False      # R100 item 15: the exact top-level shape and label (a changed label was compared by nothing and a fresh anchor was minted over it)
        if not (g.get("facts") == rec["facts"] and g.get("run_id") == rec["run_id"] and g.get("schema") == rec["schema"] and g.get("history", {}).get("bound") == rec["history"]["bound"] and g.get("history", {}).get("static") == rec["history"]["static"]): return False
        for r in SUCC:
            try: m, p = chain_transition(r, g["history"]["chains"][r], self.f.images()[r])
            except Exception: return False
            if m or p: return False
        return True
    def read(self, anchor):
        return read_record(self.f, self.c, self.evidence, anchor, self.current_use, self.source)
    def current_use(self):
        """R99 item 12: the SAME eligibility checks a run applies, reported apart from history; every check is a pure read and a failure to evaluate is a typed UNKNOWN/HELD, never ELIGIBLE"""
        cur = dict(self.entry.report()["current"]); cur.pop("eligible", None)
        cur["world"] = "ELIGIBLE" if not world_problems(self.f, self.c) else "HELD:" + ",".join(world_problems(self.f, self.c))
        try:
            sp = numeric_leg(self.f.images(), self.source)[1]; plan, dp = SV.derive(self.f.images(), self.source)      # R102: the SAME independent stored-value derivation a run applies at every effect instant, and the bound snapshot when this object holds one
            sp = list(sp) + ["stored_values:" + x for x in dp]
            if not dp and getattr(self, "_bound", None) is not None and SV.digest(plan) != self._bound: sp.append("stored_values:CHANGED_SINCE_THE_BOUND_SNAPSHOT")
            cur["stored_values"] = "ELIGIBLE" if not sp else "HELD:" + ",".join(sp)[:200]
        except Exception as e: cur["stored_values"] = "UNKNOWN:" + type(e).__name__
        try: jp = journal_problems(self.f.images()); cur["journal"] = "ELIGIBLE" if not jp else "HELD:" + ",".join(jp)[:200]      # R101 item 34: the SAME journal verification a run applies in `_preflight` (R100: a forged valid successor, a cleared evidence store or a changed pin made `run` hold while `current_use` stayed eligible)
        except Exception as e: cur["journal"] = "UNKNOWN:" + type(e).__name__
        try: self._recorded_check(); cur["recorded"] = "ELIGIBLE"      # the pinned original evidence and the recorded journal prefix, exactly as a run applies them
        except Refusal as e: cur["recorded"] = "HELD:" + e.code[-120:]
        except Exception as e: cur["recorded"] = "UNKNOWN:" + type(e).__name__
        cur["eligible"] = all(v == "ELIGIBLE" for v in cur.values()); return cur
def read_record(f, c, evidence, anchor, current_use=None, source=None):
    """-> {status, missing, problems, label, tiers, current_use}. NEVER raises on a partial loss."""
    miss, prob, tiers = [], [], {}
    try: prob += world_problems(f, c)      # a foreign pairing is INCONSISTENT whatever evidence is (or is not) carried
    except Exception as e: prob.append("world_unreadable:" + type(e).__name__)
    try: tiers["fw_only"] = f.read()["status"]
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
            try: rec = json.loads(got[0]); assert type(rec) is dict
            except Exception: prob.append("composite_evidence_unreadable"); rec = None
            if rec is not None and (rec.get("run_id") != anchor.run_id or rec.get("schema") != "sim-composite/2"): prob.append("composite_run_not_the_anchored_one"); rec = None
            if rec is not None and rec.get("label") != LABEL: prob.append("composite_evidence_label_differs"); rec = None      # R100 item 15: the recorded label is part of the evidence
            if rec is not None and not (type(rec.get("facts")) is dict and type(rec.get("history")) is dict and all(k in rec["history"] for k in ("bound", "static", "chains"))): prob.append("composite_evidence_shape"); rec = None
    if rec is not None and not prob:
        try: m2, p2 = _check(f, c, rec, f.images()) if source is None else _check(f, c, rec, f.images(), source); miss += m2; prob += p2
        except Exception as e: prob.append("check_raised:" + type(e).__name__)
    st = "COMPLETE_VERIFIED" if not miss and not prob else ("INCONSISTENT" if prob else "INCOMPLETE")
    cu = None
    if current_use is not None:
        try: cu = current_use()
        except Exception as e: cu = {"error": type(e).__name__, "eligible": False}
    return {"status": st, "missing": miss, "problems": prob, "label": LABEL, "tiers": tiers, "current_use": cu}
def carry(f, evidence, anchor):
    """the externally carried bytes of one composite (what survives a process boundary): images, anchors JSON, evidence bytes, the anchor JSON. Never raises on a missing evidence store or anchor (they are carried as absent and read back as INCOMPLETE)."""
    ev = {}
    try: ev = {k: v[0].hex() for k, v in evidence._d.items()}
    except Exception: ev = None
    return {"images": {r: {k: v.hex() for k, v in im.items()} for r, im in f.images().items()}, "anchors": f.anchors.to_json(), "evidence": ev, "anchor": anchor.to_json() if type(anchor) is CompositeAnchor else None}
def _typed(status, problems, miss=()): return {"status": status, "missing": list(miss), "problems": list(problems), "label": LABEL, "tiers": {}, "current_use": None}
def verify_cold(carried, source=None):
    """fresh-process reconstruction from CARRIED bytes only: no live object, no copied record. NEVER raises: a malformed, partial or lost boundary (non-dict carried, bad hex, non-dict JSON, an absent evidence store or anchor) is a typed INCOMPLETE (nothing to verify against) or INCONSISTENT (bytes that are present but wrong). -> read_record result"""
    from . import sim_feed as F, sim_ml_composition as M, sim_learned as LN
    if type(carried) is not dict: return _typed("INCONSISTENT", ["carried_not_a_dict"])
    try: images = {r: {k: bytes.fromhex(v) for k, v in im.items()} for r, im in carried["images"].items()}; assert type(images) is dict and all(type(k) is str for im in images.values() for k in im)
    except Exception as e: return _typed("INCONSISTENT", ["carried_images_malformed:" + type(e).__name__])
    miss = []
    try: anchors = LN.AnchorLedger.from_json(carried["anchors"])
    except Exception as e: return _typed("INCONSISTENT", ["carried_anchors_malformed:" + type(e).__name__])
    try: g = F.Feed.compose(images, anchors); c2 = M.SimFwMlConsume(g)
    except Exception as e: return _typed("INCONSISTENT", ["reconstruction_refused:" + type(e).__name__])      # a partial / foreign image set is a typed refusal, never an uncaught error
    ev = InMemoryObjectStore(); ev_ok = True
    raw = carried.get("evidence")
    if raw is None: miss.append("composite_evidence_not_carried"); ev_ok = False
    else:
        try:
            for k, v in raw.items(): ev.put_if_absent(k, bytes.fromhex(v))
        except Exception as e: return _typed("INCONSISTENT", ["carried_evidence_malformed:" + type(e).__name__])
    an = None
    try:
        if carried.get("anchor") is not None:
            j = json.loads(carried["anchor"]); assert type(j) is dict and all(type(j.get(x)) is str for x in ("run_id", "key", "digest")); an = CompositeAnchor(j["run_id"], j["key"], j["digest"])
    except Exception as e: return _typed("INCONSISTENT", ["carried_anchor_malformed:" + type(e).__name__])
    r = read_record(g, c2, ev, an, None, source)
    r["missing"] = miss + [m for m in r["missing"] if m not in miss]
    if r["status"] == "COMPLETE_VERIFIED" and miss: r["status"] = "INCOMPLETE"
    return r
