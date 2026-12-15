"""R92 A (SIM ONLY; CODER_AUTHORED; NOT production; no governed key, policy, authority or clock is appointed or inferred from anything here). Two things:

1. `check_governed(rb, ...)`: the governed fields of an accepted-feature READBACK are validated, not just the five that the R56 relation reads. R91 characterisation (Manager-reproduced, re-run here): UPSTREAM_PREDICTION_TS=61 (or the bool True), UPSTREAM_TRAIN_WINDOW=(61,62), INSTRUMENT_ID='EURUSD', UPSTREAM_EVIDENCE_CLASS='UNKNOWN' and an alien field all still passed `consume` (blockers (), effects (1,1)). Rules (all STRICT; nothing is turned into <= without evidence; exact types, bool/float times refused): present governed fields must be exactly typed and consistent; prediction < the event's knowledge boundary AND < its forecast time; train_end < prediction; the instrument is the event's; the evidence class is in the CLOSED synthetic set; when the Feed has an accepted learned construction the readback's prediction time, training window, model and generation EQUAL the stored construction. Unrecognised fields are held unless they carry the documented extension prefix `X_` (digested into the durable decision, never read as governed).
2. `ProviderLedger` / `StrictProvider`: a SYNTHETIC strict event/readback source built from separately created, versioned, append-only observations persisted OUTSIDE the request (their own object store), with a hash chain, an INDEPENDENT carried anchor (source id + expected head digest + exact version), and resolution AT USE. TRUST BOUNDARY (labelled): the ledger bytes and the carried anchor are SIM fixtures; the provider is trusted only if its store head recomputes to the anchor's digest; two equal strings or a different Python object establish no authority, and a plain callable that merely returns a dict is not a provider."""
import copy, hashlib, json, threading, contextlib
from stage_a.errors import Refusal
GOVERNED = ("FEATURE", "EVENT", "UPSTREAM_MODEL_ID", "UPSTREAM_GENERATION_ID", "CAUSAL_FOR_EVALUATED_FORECAST", "UPSTREAM_PREDICTION_TS", "UPSTREAM_TRAIN_WINDOW", "INSTRUMENT_ID", "UPSTREAM_EVIDENCE_CLASS", "UPSTREAM_CLOCK_DOMAIN")
CORE = ("FEATURE", "EVENT", "UPSTREAM_MODEL_ID", "UPSTREAM_GENERATION_ID", "CAUSAL_FOR_EVALUATED_FORECAST")
EXT = "X_"
CLASSES = ("ec",)          # the CLOSED synthetic evidence-class set of this fixture (not a governed vocabulary)
SYN_CLOCK = "SYN-CLOCK-1"  # a synthetic clock-domain label; no clock is appointed
def _int(x): return type(x) is int
def _held(code, what=""): raise Refusal(str(what), code="SIM_PROVIDER_" + code + "_HELD")
def _d(o): return hashlib.sha256(json.dumps(o, sort_keys=True, separators=(",", ":"), default=list).encode("utf-8")).hexdigest()
def check_governed(rb, *, event, construction=None, require_all=False, classes=CLASSES, clock_domain=None):
    """-> (problems, ext_digest). Pure; reads nothing but its arguments."""
    P = []
    if type(rb) is not dict: return ["READBACK_NOT_A_DICT"], ""
    ext = {k: rb[k] for k in rb if type(k) is str and k.startswith(EXT)}
    for k in rb:
        if not (type(k) is str and (k in GOVERNED or k.startswith(EXT))): P.append("UNRECOGNISED_FIELD:" + repr(k)[:40])
    if require_all: P += ["MISSING:" + k for k in GOVERNED if k not in rb]
    pts, tw = rb.get("UPSTREAM_PREDICTION_TS"), rb.get("UPSTREAM_TRAIN_WINDOW")
    if "UPSTREAM_PREDICTION_TS" in rb:
        if not _int(pts): P.append("PREDICTION_TS_NOT_AN_EXACT_INT")
        else:
            if not pts < event.knowledge_boundary: P.append("PREDICTION_NOT_BEFORE_THE_KNOWLEDGE_BOUNDARY")
            if not pts < event.forecast_ts: P.append("PREDICTION_NOT_BEFORE_THE_FORECAST")
            if construction is not None and pts != construction.prediction_ts: P.append("PREDICTION_TS_DIFFERS_FROM_THE_CONSTRUCTION")
    if "UPSTREAM_TRAIN_WINDOW" in rb:
        if not (type(tw) in (tuple, list) and len(tw) == 2 and all(_int(x) for x in tw)): P.append("TRAIN_WINDOW_NOT_TWO_EXACT_INTS")
        else:
            if not tw[0] <= tw[1]: P.append("TRAIN_WINDOW_REVERSED")
            if not tw[1] < event.knowledge_boundary: P.append("TRAINING_NOT_BEFORE_THE_KNOWLEDGE_BOUNDARY")
            if _int(pts) and not tw[1] < pts: P.append("TRAINING_NOT_BEFORE_THE_PREDICTION")
            if construction is not None and list(tw) != list(construction.train_window): P.append("TRAIN_WINDOW_DIFFERS_FROM_THE_CONSTRUCTION")
    if "INSTRUMENT_ID" in rb and (rb["INSTRUMENT_ID"] != event.instrument_id or (construction is not None and rb["INSTRUMENT_ID"] != construction.instrument)): P.append("INSTRUMENT_NOT_THE_EVENTS")
    if "UPSTREAM_EVIDENCE_CLASS" in rb and not (type(rb["UPSTREAM_EVIDENCE_CLASS"]) is str and rb["UPSTREAM_EVIDENCE_CLASS"] in classes): P.append("EVIDENCE_CLASS_NOT_IN_THE_CLOSED_SET")
    if "UPSTREAM_CLOCK_DOMAIN" in rb and (clock_domain is None or rb["UPSTREAM_CLOCK_DOMAIN"] != clock_domain): P.append("CLOCK_DOMAIN_INCOMPATIBLE")
    if construction is not None:
        for k, v in (("UPSTREAM_MODEL_ID", construction.upstream[0]), ("UPSTREAM_GENERATION_ID", construction.upstream[1])):
            if k in rb and rb[k] != v: P.append(k + "_DIFFERS_FROM_THE_CONSTRUCTION")
    return P, (_d(ext) if ext else "")
FENCE_WAIT = 3.0      # R96: the BOUNDED wait of a ledger append behind an active USE fence (never an unbounded block: a withdrawal that cannot enter is REFUSED with a typed reason and may be retried)
_FENCES = {}; _FENCES_G = threading.Lock(); _USES = {}      # R97: (store id, source) -> {thread id: active-use depth}
def _fence_for(store, src):
    """R96 SIM serialisation: one reentrant fence per (store object, source id), in-process only (the SIM store has no cross-process conditional write; stated limit, not a durability claim)"""
    with _FENCES_G: return _FENCES.setdefault((id(store), src), threading.RLock())
class ProviderLedger:
    """append-only hash-chained observation records in the provider's OWN store: kind PUBLISH / REVOKE / RESTORE. `head()` is what an independent anchor pins."""
    PFX = "SIMULATION/provider/"
    def __init__(self, store, source_id): self.st, self.src = store, source_id
    def _key(self, n): return "%s%s/%08d" % (self.PFX, self.src, n)
    def records(self):
        keys = sorted(self.st.list_prefix(self.PFX + self.src + "/")); out = []; prev = ""
        for i, k in enumerate(keys):
            if k != self._key(i + 1): _held("LEDGER_NOT_CONTIGUOUS", k)
            got = self.st.get(k); rec = json.loads(got[0])
            if rec.get("prev") != prev or rec.get("seq") != i + 1 or rec.get("source_id") != self.src: _held("LEDGER_CHAIN_BROKEN", k)
            prev = _d(rec); out.append(rec)
        return out
    def head(self): r = self.records(); return (len(r), _d(r[-1]) if r else "")
    @contextlib.contextmanager
    def use_fence(self):
        """held by a consumer from its strict read through its commit. R97: an append is refused from EVERY thread while a use is active, INCLUDING the holding thread (a change inside the use is never a successful intervening change): another thread waits at most FENCE_WAIT and is then refused (typed); the holding thread is refused at once (typed, `..._BY_THE_SAME_THREAD`). Reentrant USES (nested) are counted per thread."""
        key = (id(self.st), self.src); f = _fence_for(self.st, self.src); f.acquire()
        with _FENCES_G: d = _USES.setdefault(key, {}); t = threading.get_ident(); d[t] = d.get(t, 0) + 1
        try: yield
        finally:
            with _FENCES_G:
                d[t] -= 1
                if d[t] == 0: del d[t]
            f.release()
    def append(self, kind, body):
        key = (id(self.st), self.src)
        with _FENCES_G: mine = _USES.get(key, {}).get(threading.get_ident(), 0)
        if mine: _held("LEDGER_APPEND_INSIDE_AN_ACTIVE_USE_BY_THE_SAME_THREAD", kind)
        f = _fence_for(self.st, self.src)
        if not f.acquire(timeout=FENCE_WAIT): _held("LEDGER_APPEND_FENCED_BY_AN_ACTIVE_USE", kind)
        try: return self._append(kind, body)
        finally: f.release()
    def _append(self, kind, body):
        r = self.records(); rec = dict(body, kind=kind, seq=len(r) + 1, prev=_d(r[-1]) if r else "", source_id=self.src)
        if not self.st.put_if_absent(self._key(rec["seq"]), json.dumps(rec, sort_keys=True).encode("utf-8")): _held("LEDGER_APPEND_RACED", rec["seq"])
        return rec
    def publish(self, *, feature, instrument, event, model, generation, train_window, prediction_ts, evidence_class, clock_domain, version, available_at, observation_version="obs-1", proof_mode="SYN_LEDGER_HASH_CHAIN_ANCHOR", causal_method="SYN-CAUSAL-METHOD-1", model_version="mv-1"):
        """R94: besides the feature `version` (what the anchor pins), a record carries the OBSERVATION version, the proof mode, the full causal method and the upstream MODEL VERSION (distinct from the model id, the feature version and the generation); all are returned as extension fields and so are digested into the request"""
        return self.append("PUBLISH", dict(feature=list(feature), instrument=instrument, event=list(event), model=model, generation=generation, train_window=list(train_window), prediction_ts=prediction_ts, evidence_class=evidence_class, clock_domain=clock_domain, version=version, available_at=available_at, observation_version=observation_version, proof_mode=proof_mode, causal_method=causal_method, model_version=model_version))
    def revoke(self, feature, version): return self.append("REVOKE", dict(feature=list(feature), version=version))
    def restore(self, feature, version): return self.append("RESTORE", dict(feature=list(feature), version=version))
    def resolve(self, feature, event):
        """fold the history: the ACTIVE observations of this feature + event; exactly one is required"""
        state = {}
        for r in self.records():
            k = (tuple(r["feature"]), r["version"])
            if r["kind"] == "PUBLISH":
                if k in state: _held("DUPLICATE_PUBLISH_OF_THE_SAME_VERSION", k)      # a changed answer for one version is a conflict, never a silent overwrite
                state[k] = (r, True)
            elif r["kind"] in ("REVOKE", "RESTORE") and k not in state: _held(r["kind"] + "_OF_UNPUBLISHED", k)
            elif r["kind"] == "REVOKE": state[k] = (state[k][0], False)
            elif r["kind"] == "RESTORE": state[k] = (state[k][0], True)
        cand = [r for (r, on) in state.values() if on and tuple(r["feature"]) == tuple(feature) and list(r["event"]) == list(event)]
        if not cand: _held("UNKNOWN_OR_REVOKED", feature)
        if len(cand) != 1: _held("AMBIGUOUS", len(cand))
        return cand[0]
class Anchor:
    """the INDEPENDENT carried expectation: source id, ledger length and head digest, exact feature version, clock domain. Never derived from the request or from the provider being checked."""
    def __init__(self, source_id, seq, head, version, clock_domain): self.source_id, self.seq, self.head, self.version, self.clock_domain = source_id, seq, head, version, clock_domain
    @classmethod
    def of(cls, ledger, version, clock_domain=SYN_CLOCK): s, h = ledger.head(); return cls(ledger.src, s, h, version, clock_domain)
class StrictProvider:
    """the readback callable. Resolves AT USE from the ledger bytes; builds the governed dict from the STORED observation (never from caller data); checks the head against the carried anchor."""
    strict_governed = True      # R96: informational only; a strict provider is recognised by its TYPE (`is_strict`), never by this attribute
    def __init__(self, ledger, anchor): self.ledger, self.anchor = ledger, anchor
    def use_fence(self): return self.ledger.use_fence()
    def __call__(self, fid, ver, ev):
        if type(self.anchor) is not Anchor or self.anchor.source_id != self.ledger.src: _held("ANCHOR_MISSING_OR_FOREIGN", self.ledger.src)
        if ver != self.anchor.version: _held("STALE_VERSION", ver)
        seq, head = self.ledger.head()
        if (seq, head) != (self.anchor.seq, self.anchor.head): _held("HEAD_DIFFERS_FROM_THE_CARRIED_ANCHOR", seq)
        o = self.ledger.resolve((fid, ver), (ev.forecast_ts, ev.instrument_id, ev.target_horizon_id))
        pv = o.get("version")
        if not (type(pv) is type(ver) is type(self.anchor.version) and pv == ver == self.anchor.version and tuple(o["feature"]) == (fid, ver)): _held("PUBLICATION_VERSION_NOT_THE_FEATURE_AND_ANCHOR_VERSION", pv)      # R95: the PUBLICATION's own version must agree exactly (type and value) with the requested feature version AND the carried anchor, on the first call and on every retry (R94 let a publication versioned OTHER_VERSION answer a feature/anchor of 1)
        if o["clock_domain"] != self.anchor.clock_domain: _held("CLOCK_DOMAIN_INCOMPATIBLE", o["clock_domain"])
        if not (_int(o["prediction_ts"]) and _int(o["available_at"]) and all(_int(x) for x in o["train_window"])): _held("TIME_NOT_AN_EXACT_INT", o["feature"])
        if not o["prediction_ts"] <= o["available_at"]: _held("PREDICTION_AFTER_ITS_AVAILABILITY", o["feature"])
        bound = min(ev.knowledge_boundary, ev.forecast_ts)
        if not (type(bound) is int and o["available_at"] < bound): _held("AVAILABLE_AT_NOT_BEFORE_THE_USE_BOUNDARY", o["available_at"])      # R94: the PROVIDER availability (not the Tracker's durable canonical acceptance stamp) must be strictly before every applicable use boundary; equality is held
        return {"FEATURE": (fid, ver), "EVENT": ev, "UPSTREAM_MODEL_ID": o["model"], "UPSTREAM_GENERATION_ID": o["generation"], "CAUSAL_FOR_EVALUATED_FORECAST": True, "UPSTREAM_PREDICTION_TS": o["prediction_ts"], "UPSTREAM_TRAIN_WINDOW": tuple(o["train_window"]), "INSTRUMENT_ID": o["instrument"], "UPSTREAM_EVIDENCE_CLASS": o["evidence_class"], "UPSTREAM_CLOCK_DOMAIN": o["clock_domain"],
                "X_PROVIDER_ID": self.ledger.src, "X_OBSERVATION_VERSION": o.get("observation_version", ""), "X_PROOF_MODE": o.get("proof_mode", ""), "X_CAUSAL_METHOD": o.get("causal_method", ""), "X_UPSTREAM_MODEL_VERSION": o.get("model_version", ""), "X_PROVIDER_AVAILABLE_AT": o["available_at"]}      # R94: extension identity fields, digested into the request (never read as governed)

def is_strict(readback): return isinstance(readback, StrictProvider)      # R96: an attribute a callback sets is self-attestation and never counts
